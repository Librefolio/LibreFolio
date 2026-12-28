/**
 * The engine of the designer's sheets: colour mixes, WCAG contrast, CIEDE2000, the verdicts, the answer to copy, the
 * screenshots with their lightbox. From the script she wrote for round 5 (26/12/2026).
 *
 * A classic script on purpose: a sheet opens with a double click, and a browser loads no module from `file://`. It needs
 * `colours.js` before it, which `build.mjs` writes from the app's own files: no colour is written here.
 *
 *     <script src="colours.js"></script>
 *     <script src="engine.js"></script>
 *     <script>const {colour, deltaE00, distanceBadge} = window.LF;</script>
 *
 * A sheet types no figure: every contrast and every distance is computed from the values it draws. The two rulers are the
 * ones of the gates (`frontend/src/__tests__/colorDistance.ts`, `frontend/scripts/theme/theme-roles.mjs`), written out
 * again here because a sheet can import nothing; `frontend/src/lib/theme/reviewWorkbench.test.ts` holds them equal.
 */
(() => {
    const COLOURS = window.LF_COLOURS;
    if (!COLOURS) throw new Error('colours.js is missing: build the folder with scripts/visual_review/build_workbench.py');

    /** The answers are kept in the browser, apart for each built folder. */
    const STORAGE_KEY = `lf-workbench:${COLOURS.name}`;

    /** A role of tokens.css in a theme, without its prefix: `colour('cat-stock', 'dark')`. */
    function colour(role, theme) {
        const pair = COLOURS.roles[role];
        if (!pair) throw new Error(`no colour role «${role}» in tokens.css`);
        return pair[theme];
    }

    // --- The colours -------------------------------------------------------------------------------------------------

    /** Three or six digits, with or without the `#` → `#RRGGBB`; `null` for anything else, so a field can say it is wrong. */
    function normalizeHex(text) {
        const digits = String(text ?? '')
            .trim()
            .replace(/^#/, '');
        if (/^[0-9a-f]{3}$/i.test(digits)) return `#${digits.replace(/./g, '$&$&').toUpperCase()}`;
        return /^[0-9a-f]{6}$/i.test(digits) ? `#${digits.toUpperCase()}` : null;
    }

    /** The three channels, 0–255. Anything that is not an opaque colour is an error: a silent black would be judged. */
    function hexToRgb(hex) {
        const value = normalizeHex(hex);
        if (!value) throw new Error(`«${hex}» is not an opaque colour (#RRGGBB)`);
        return [1, 3, 5].map((start) => parseInt(value.slice(start, start + 2), 16));
    }

    const toLinear = (channel) => {
        const c = channel / 255;
        return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    };

    /** Hue in degrees, saturation and lightness in percent, whole numbers. */
    function hslOf(hex) {
        const [r, g, b] = hexToRgb(hex).map((channel) => channel / 255);
        const max = Math.max(r, g, b);
        const min = Math.min(r, g, b);
        const spread = max - min;
        const l = (max + min) / 2;
        let h = 0;
        if (spread > 0) {
            if (max === r) h = ((g - b) / spread + (g < b ? 6 : 0)) * 60;
            else if (max === g) h = ((b - r) / spread + 2) * 60;
            else h = ((r - g) / spread + 4) * 60;
        }
        const s = spread === 0 ? 0 : spread / (l > 0.5 ? 2 - max - min : max + min);
        return {h: Math.round(h), s: Math.round(s * 100), l: Math.round(l * 100)};
    }

    /** `share` of the first colour over the second, in sRGB: the tint of a badge is 0.14 of its colour on the card. */
    function mixSrgb(first, second, share) {
        const under = hexToRgb(second);
        const channels = hexToRgb(first).map((channel, index) => Math.round(channel * share + under[index] * (1 - share)));
        return `#${channels.map((channel) => channel.toString(16).padStart(2, '0')).join('')}`.toUpperCase();
    }

    // --- The contrast, WCAG 2.1 -------------------------------------------------------------------------------------

    function relativeLuminance(hex) {
        const [r, g, b] = hexToRgb(hex).map(toLinear);
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    }

    function contrastRatio(first, second) {
        const [low, high] = [relativeLuminance(first), relativeLuminance(second)].sort((a, b) => a - b);
        return (high + 0.05) / (low + 0.05);
    }

    /** The text of the app, light's or dark's, that reads better over a colour. */
    function readableTextOn(hex) {
        const texts = [colour('text-primary', 'light'), colour('text-primary', 'dark')];
        return contrastRatio(hex, texts[0]) >= contrastRatio(hex, texts[1]) ? texts[0] : texts[1];
    }

    // --- The distance, CIEDE2000 ------------------------------------------------------------------------------------

    /** `#RRGGBB` → CIELAB, D65. */
    function labOf(hex) {
        const [r, g, b] = hexToRgb(hex).map(toLinear);
        const f = (t) => (t > 216 / 24389 ? Math.cbrt(t) : ((24389 / 27) * t + 16) / 116);
        const x = f((r * 0.4124564 + g * 0.3575761 + b * 0.1804375) / 0.95047);
        const y = f(r * 0.2126729 + g * 0.7151522 + b * 0.072175);
        const z = f((r * 0.0193339 + g * 0.119192 + b * 0.9503041) / 1.08883);
        return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
    }

    /** CIEDE2000 between two CIELAB colours, kL = kC = kH = 1, as Sharma, Wu and Dalal (2005) write it. */
    function ciede2000([L1, a1, b1], [L2, a2, b2]) {
        const rad = Math.PI / 180;
        const mean7 = ((Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2) ** 7;
        const G = 0.5 * (1 - Math.sqrt(mean7 / (mean7 + 25 ** 7)));
        const [a1p, a2p] = [(1 + G) * a1, (1 + G) * a2];
        const [C1, C2] = [Math.hypot(a1p, b1), Math.hypot(a2p, b2)];
        const hueOf = (b, a) => (a === 0 && b === 0 ? 0 : (Math.atan2(b, a) / rad + 360) % 360);
        const [h1, h2] = [hueOf(b1, a1p), hueOf(b2, a2p)];
        const grey = C1 * C2 === 0;

        let dh = grey ? 0 : h2 - h1;
        if (dh > 180) dh -= 360;
        else if (dh < -180) dh += 360;
        let h = h1 + h2;
        if (!grey) {
            if (Math.abs(h1 - h2) <= 180) h /= 2;
            else h = h < 360 ? (h + 360) / 2 : (h - 360) / 2;
        }
        const L = (L1 + L2) / 2;
        const C = (C1 + C2) / 2;
        const T = 1 - 0.17 * Math.cos((h - 30) * rad) + 0.24 * Math.cos(2 * h * rad) + 0.32 * Math.cos((3 * h + 6) * rad) - 0.2 * Math.cos((4 * h - 63) * rad);
        const C7 = C ** 7;
        const RT = -2 * Math.sqrt(C7 / (C7 + 25 ** 7)) * Math.sin(60 * Math.exp(-(((h - 275) / 25) ** 2)) * rad);
        const dL = (L2 - L1) / (1 + (0.015 * (L - 50) ** 2) / Math.sqrt(20 + (L - 50) ** 2));
        const dC = (C2 - C1) / (1 + 0.045 * C);
        const dH = (2 * Math.sqrt(C1 * C2) * Math.sin((dh / 2) * rad)) / (1 + 0.015 * C * T);
        return Math.sqrt(dL ** 2 + dC ** 2 + dH ** 2 + RT * dC * dH);
    }

    const deltaE00 = (first, second) => ciede2000(labOf(first), labOf(second));

    // --- The verdicts -----------------------------------------------------------------------------------------------

    /** Under `near` two colours are confused, from `distinct` they are told apart; between the two, only by a shape too. */
    const DISTANCE = {
        usual: {near: 5, distinct: 10, bad: 'Confonde <5', warn: 'Vicino 5–9,9', ok: 'Distinto ≥10'},
        strict: {near: 10, distinct: 14, bad: 'Critico <10', warn: 'Vicino 10–13,9', ok: 'Molto distinto ≥14'},
    };
    const CONTRAST = {near: 3, distinct: 4.5, bad: '<3 basso', warn: 'UI ≥3', ok: 'AA ≥4,5'};
    const CONTRAST_HELP = {
        bad: 'Sotto 3:1: non basta né per un testo né per un segno',
        warn: 'Da 3:1: basta per icone, bordi, grafici e testo grande, non per un testo normale',
        ok: 'Da 4,5:1: un testo normale si legge',
    };

    /** Judged on the exact figure, as the gates do. */
    const levelOf = (value, limits) => (value < limits.near ? 'bad' : value < limits.distinct ? 'warn' : 'ok');
    const distanceLevel = (distance, scale = 'usual') => levelOf(distance, DISTANCE[scale]);
    const contrastLevel = (ratio) => levelOf(ratio, CONTRAST);

    const inItalian = (value, decimals) => Number(value).toFixed(decimals).replace('.', ',');
    /** Cut, not rounded: the small addition only gives back what the binary form of a decimal lost. */
    const cut = (value, decimals) => Math.floor(value * 10 ** decimals + 1e-9) / 10 ** decimals;

    /** A distance to one decimal. Rounding never helps it pass: 9.96 is written 9,9, since it is judged under 10. */
    function shownDistance(distance) {
        const rounded = Number(distance.toFixed(1));
        const passes = [DISTANCE.usual, DISTANCE.strict].some(({near, distinct}) => [near, distinct].some((limit) => distance < limit && rounded >= limit));
        return inItalian(passes ? cut(distance, 1) : rounded, 1);
    }

    /** A contrast to two decimals, always cut: 4.497 is 4,49. */
    const shownContrast = (ratio) => inItalian(cut(ratio, 2), 2);

    /** A name or a title inside a piece of HTML, text or attribute. */
    const escapeHtml = (text) => String(text).replace(/[&<>"]/g, (sign) => `&#${sign.charCodeAt(0)};`);

    const badge = (level, text, help) => `<span class="status-pill status-${level}"${help ? ` title="${escapeHtml(help)}"` : ''}>${escapeHtml(text)}</span>`;

    function distanceBadge(distance, scale = 'usual') {
        const level = distanceLevel(distance, scale);
        return badge(level, DISTANCE[scale][level]);
    }

    function contrastBadge(ratio) {
        const level = contrastLevel(ratio);
        return badge(level, CONTRAST[level], CONTRAST_HELP[level]);
    }

    // --- The answers, kept in the browser ---------------------------------------------------------------------------

    function getAnswers() {
        try {
            return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}');
        } catch {
            return {};
        }
    }

    /** The answer of a question: in the toolbar's `#decision-text`, and kept for the sheet that collects them all. */
    function setAnswer(question, text) {
        const shown = document.getElementById('decision-text');
        if (shown) {
            shown.textContent = text;
            shown.title = text;
        }
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify({...getAnswers(), [question]: text}));
        } catch {
            // A browser may refuse to store anything for a file:// page: the answer can still be copied.
        }
    }

    function clearAnswers() {
        try {
            localStorage.removeItem(STORAGE_KEY);
        } catch {
            // Nothing was stored.
        }
    }

    function copyText(text, button) {
        const byHand = () => window.prompt('Copia la risposta:', text);
        if (!navigator.clipboard?.writeText) return byHand();
        navigator.clipboard.writeText(text).then(() => {
            if (!button) return;
            const before = button.textContent;
            button.textContent = 'Copiato!';
            setTimeout(() => (button.textContent = before), 1400);
        }, byHand);
    }

    // --- The screenshots --------------------------------------------------------------------------------------------

    function openLightbox(image) {
        let box = document.getElementById('lightbox');
        if (!box) {
            box = document.createElement('div');
            box.id = 'lightbox';
            box.className = 'lightbox';
            box.setAttribute('role', 'dialog');
            box.setAttribute('aria-modal', 'true');
            box.setAttribute('aria-label', 'Schermata ingrandita');
            box.innerHTML = '<div class="lightbox-inner"><img alt="" /><div class="lightbox-bar"><span></span><button type="button" class="lightbox-close">Chiudi (Esc)</button></div></div>';
            document.body.append(box);
            const close = () => box.classList.remove('open');
            box.addEventListener('click', (event) => event.target === box && close());
            box.querySelector('button').addEventListener('click', close);
            document.addEventListener('keydown', (event) => event.key === 'Escape' && close());
        }
        const large = box.querySelector('img');
        large.src = image.getAttribute('src');
        large.alt = image.alt;
        box.querySelector('span').textContent = image.alt;
        box.classList.add('open');
        box.querySelector('button').focus();
    }

    /** The screens of today under a proposal, each opening large: `[{code, label, fileLight, fileDark}]`. */
    function renderShots(containerId, shots) {
        const figure = (shot, file, theme, word) => {
            const caption = escapeHtml([shot.code, word, shot.label].filter(Boolean).join(' · '));
            return `<figure class="shot-card only-${theme}"><img src="${escapeHtml(file)}" alt="${caption}" /><figcaption class="shot-cap"><span>${caption}</span><span>Clicca per ingrandire</span></figcaption></figure>`;
        };
        const container = document.getElementById(containerId);
        container.innerHTML = shots.map((shot) => (shot.fileLight ? figure(shot, shot.fileLight, 'light', 'chiaro') : '') + (shot.fileDark ? figure(shot, shot.fileDark, 'dark', 'scuro') : '')).join('');
        container.addEventListener('click', (event) => event.target.closest('.shot-card img') && openLightbox(event.target));
    }

    // --- The toolbar ------------------------------------------------------------------------------------------------

    /** The filter of the themes (`data-view-btn`) and the copy of the answer (`#copy-btn`), where the page has them. */
    function initPage() {
        const views = [...document.querySelectorAll('[data-view-btn]')];
        for (const button of views) {
            button.addEventListener('click', () => {
                document.body.dataset.view = button.dataset.viewBtn;
                for (const other of views) other.classList.toggle('active', other === button);
            });
        }
        const copy = document.getElementById('copy-btn');
        copy?.addEventListener('click', () => copyText(document.getElementById('decision-text')?.textContent ?? '', copy));
    }

    window.LF = {
        COLOURS,
        DISTANCE,
        colour,
        normalizeHex,
        hexToRgb,
        hslOf,
        mixSrgb,
        contrastRatio,
        readableTextOn,
        labOf,
        ciede2000,
        deltaE00,
        distanceLevel,
        contrastLevel,
        shownDistance,
        shownContrast,
        inItalian,
        escapeHtml,
        distanceBadge,
        contrastBadge,
        getAnswers,
        setAnswer,
        clearAnswers,
        copyText,
        renderShots,
        initPage,
    };
})();
