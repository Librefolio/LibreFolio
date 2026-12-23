"""
PN-C2 (release 1.5, project 67): the three layers of the tax on the sales of a plan, in their one home,
``financial_math/taxes.py``.

The layers, in order: what a foreign source withholds on a gain, then the offset of gains and losses inside one basket of one
tax scope (losses carried from earlier years first), then the domestic rate. Generic on the number type, as ``fees`` and
``oriented_rate`` are: the same lines serve ``Decimal``, ``Fraction`` and the planner's ``ExactRatio``.

The figures are the hand-computed cases of the specification (REB §11): T8, T9, T10, and the weighing example of §14 n. 6.

Pure: no server, no database.
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

import pytest

from backend.app.services.financial_math.taxes import basket_tax, gain_tax, sale_gain, share_of_basket_tax, tax_on_sale
from backend.app.services.pac_allocator.numeric import ExactRatio

NUMBER_TYPES = [
    pytest.param(lambda n, d=1: Decimal(n) / Decimal(d), Decimal, id="decimal"),
    pytest.param(lambda n, d=1: Fraction(n, d), Fraction, id="fraction"),
    pytest.param(lambda n, d=1: ExactRatio(n, d), ExactRatio, id="exact-ratio"),
]
each_number_type = pytest.mark.parametrize(("number", "kind"), NUMBER_TYPES)


def _sale(number, gain, rate=(26, 100), foreign=(0, 1)):
    return tax_on_sale(gain=number(*gain) if isinstance(gain, tuple) else number(gain), tax_rate=number(*rate), foreign_rate=number(*foreign))


@each_number_type
def test_realized_gain_keeps_its_sign(number, kind):
    """The fee is inside the gain; proceeds below the cost are a loss, never a zero."""
    assert sale_gain(proceeds=number(100), fee=number(2), cost=number(80)) == number(18)
    loss = sale_gain(proceeds=number(81), fee=number(2), cost=number(80))
    assert loss == number(-1) and type(loss) is kind
    sale = _sale(number, -1)
    assert (sale.gain, sale.loss, sale.foreign_withheld, sale.taxed_gain) == (number(0), number(1), number(0), number(0))


@each_number_type
def test_foreign_withholding_comes_first(number, kind):
    """T10: a gain of 1 000, 10 % withheld abroad, 26 % at home: 100, then 26 % of the 900 left, 334 in all."""
    sale = _sale(number, 1000, foreign=(1, 10))
    assert (sale.foreign_withheld, sale.taxed_gain, gain_tax(sale)) == (number(100), number(900), number(234))
    assert sale.foreign_withheld + gain_tax(sale) == number(334)
    assert type(gain_tax(sale)) is kind


@each_number_type
def test_basket_nets_losses_inside_one_scope(number, kind):
    """T8: a loss of 300 and a gain of 300 in one basket owe nothing, and leave nothing behind."""
    result = basket_tax(gains=[_sale(number, 300)], losses=[_sale(number, -300)], carried=number(0), reference_rate=number(26, 100))
    assert (result.gains, result.losses, result.losses_used, result.taxable, result.tax, result.loss_left) == (number(300), number(300), number(300), number(0), number(0), number(0))
    assert type(result.tax) is kind


@each_number_type
def test_gain_outside_a_basket_is_taxed_and_the_loss_remains(number, kind):
    """T9: the gain has no basket and pays 78; the loss finds no gain and stays, 300 nominal euros."""
    assert gain_tax(_sale(number, 300)) == number(78)
    result = basket_tax(gains=[], losses=[_sale(number, -300)], carried=number(0), reference_rate=number(26, 100))
    assert (result.tax, result.loss_left) == (number(0), number(300))


@each_number_type
def test_losses_weigh_by_the_rate_of_their_asset(number, kind):
    """§14 n. 6: a loss of 1 000 at 12.5 % against a gain of 1 000 at 26 % leaves 135 to pay (260 less 125). In euros at the
    basket's 26 %, the loss counts for 1000 × 12.5 / 26."""
    result = basket_tax(gains=[_sale(number, 1000)], losses=[_sale(number, -1000, rate=(125, 1000))], carried=number(0), reference_rate=number(26, 100))
    assert result.tax == number(135)
    if kind is not Decimal:  # 1000 × 12.5 / 26 does not terminate
        assert (result.losses, result.taxable) == (number(125000, 260), number(135000, 260))


@each_number_type
def test_carried_losses_enter_at_the_basket_reference_rate_and_before_the_plans_own(number, kind):
    """A gain of 300 with 100 carried: 200 taxable, 52 to pay. The carried losses go first; what they leave unused stays, and
    the tax is never negative."""
    first = basket_tax(gains=[_sale(number, 300)], losses=[], carried=number(100), reference_rate=number(26, 100))
    assert (first.carried_used, first.taxable, first.tax, first.loss_left) == (number(100), number(200), number(52), number(0))
    both = basket_tax(gains=[_sale(number, 300)], losses=[_sale(number, -250)], carried=number(200), reference_rate=number(26, 100))
    assert (both.carried_used, both.losses_used, both.tax, both.loss_left) == (number(200), number(100), number(0), number(150))
    over = basket_tax(gains=[_sale(number, 300)], losses=[], carried=number(1000), reference_rate=number(26, 100))
    assert (over.carried_used, over.tax, over.loss_left) == (number(300), number(0), number(700))


@each_number_type
def test_a_basket_without_a_reference_rate_still_nets_its_sales(number, kind):
    """A reference rate of zero is accepted: a carried loss is worth nothing in it and stays whole, the plan's own losses still
    offset at their Assets' rates, and the euros shown are at the highest of those rates. No division by zero, also when no
    rate is above zero."""
    result = basket_tax(gains=[_sale(number, 300)], losses=[_sale(number, -100)], carried=number(50), reference_rate=number(0))
    assert (result.gains, result.losses, result.carried_used, result.taxable, result.tax, result.loss_left) == (number(300), number(100), number(0), number(200), number(52), number(50))
    free = basket_tax(gains=[_sale(number, 300, rate=(0, 1))], losses=[], carried=number(0), reference_rate=number(0))
    assert (free.tax, free.loss_left) == (number(0), number(0))


@each_number_type
def test_the_tax_of_a_basket_belongs_to_its_gains_in_proportion_to_their_weight(number, kind):
    """U12: 135 of tax on two gains weighing 200 and 50 is 108 and 27; a basket that owes nothing gives nothing to anyone."""
    shares = [share_of_basket_tax(tax=number(135), weight=number(weight), total_weight=number(250)) for weight in (200, 50)]
    assert shares == [number(108), number(27)]
    assert share_of_basket_tax(tax=number(0), weight=number(0), total_weight=number(0)) == number(0)


@each_number_type
@pytest.mark.parametrize(("field", "value"), [("tax_rate", (-1, 1)), ("tax_rate", (11, 10)), ("foreign_rate", (-1, 1)), ("foreign_rate", (11, 10))])
def test_a_rate_outside_zero_and_one_is_refused(number, kind, field, value):
    with pytest.raises(ValueError, match=field):
        tax_on_sale(**({"gain": number(1), "tax_rate": number(1, 4), "foreign_rate": number(0)} | {field: number(*value)}))


@each_number_type
def test_negative_amounts_are_refused(number, kind):
    for name in ("proceeds", "fee", "cost"):
        with pytest.raises(ValueError, match=name):
            sale_gain(**({"proceeds": number(1), "fee": number(1), "cost": number(1)} | {name: number(-1)}))
    with pytest.raises(ValueError, match="carried"):
        basket_tax(gains=[], losses=[], carried=number(-1), reference_rate=number(1, 4))
    with pytest.raises(ValueError, match="reference_rate"):
        basket_tax(gains=[], losses=[], carried=number(1), reference_rate=number(5, 4))
