/**
 * The image editor of the files page: which pending image is being edited, and where the edited file goes back.
 */
import {describe, expect, it, vi} from 'vitest';
import {createImageEdit} from './imageEdit.svelte';

const image = (name: string) => new File(['synthetic'], name, {type: 'image/png'});

function setup() {
    const replaceFile = vi.fn<(index: number, file: File) => void>();
    return {replaceFile, edit: createImageEdit(replaceFile)};
}

const state = (edit: ReturnType<typeof createImageEdit>) => ({show: edit.show, file: edit.file, index: edit.index});

const CLOSED = {show: false, file: null, index: null};

describe('createImageEdit', () => {
    it('starts closed, and opens on the chosen image', () => {
        const {edit} = setup();
        expect(state(edit)).toEqual(CLOSED);

        const original = image('original.png');
        edit.open({file: original, index: 2});

        expect(edit.show).toBe(true);
        expect(edit.file).toBe(original);
        expect(edit.index).toBe(2);
    });

    it('puts the edited file at the edited position, the first one included, and closes', () => {
        const {edit, replaceFile} = setup();
        const edited = image('edited.png');

        edit.open({file: image('original.png'), index: 0});
        edit.complete({url: null, file: edited});

        expect(replaceFile.mock.calls).toEqual([[0, edited]]);
        expect(state(edit)).toEqual(CLOSED);
    });

    it('closes on cancel without replacing anything', () => {
        const {edit, replaceFile} = setup();

        edit.open({file: image('original.png'), index: 1});
        edit.cancel();

        expect(replaceFile).not.toHaveBeenCalled();
        expect(state(edit)).toEqual(CLOSED);
    });

    it('sends a second edit to its own position', () => {
        const {edit, replaceFile} = setup();
        const first = image('first-edited.png');
        const second = image('second-edited.png');

        edit.open({file: image('first.png'), index: 0});
        edit.complete({url: null, file: first});
        edit.open({file: image('second.png'), index: 3});
        edit.complete({url: null, file: second});

        expect(replaceFile.mock.calls).toEqual([
            [0, first],
            [3, second],
        ]);
    });
});
