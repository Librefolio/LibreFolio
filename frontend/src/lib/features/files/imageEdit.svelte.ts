/**
 * The image waiting to be uploaded that the user is editing: which one, and whether the editor is open. The editor hands
 * back the edited file, which takes the original's place in the uploader's list.
 */
export function createImageEdit(replaceFile: (index: number, file: File) => void) {
    let show = $state(false);
    let file = $state.raw<File | null>(null);
    /** The position of the image in the uploader's list. */
    let index = $state<number | null>(null);

    function close() {
        show = false;
        file = null;
        index = null;
    }

    return {
        get show() {
            return show;
        },
        get file() {
            return file;
        },
        get index() {
            return index;
        },
        open(target: {file: File; index: number}) {
            file = target.file;
            index = target.index;
            show = true;
        },
        complete({file: edited}: {url: string | null; file: File}) {
            if (index !== null) replaceFile(index, edited);
            close();
        },
        cancel: close,
    };
}
