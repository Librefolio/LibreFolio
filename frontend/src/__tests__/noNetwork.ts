/**
 * No unit test reaches a server: in jsdom, a request that no test stands in for fails at once, as with the server off.
 *
 * Left to jsdom it would go out for real and fail when it likes, often after its test has ended. What the app then writes
 * to the console finds Vitest closing the worker, and on a busy machine the run ends in error with every test green.
 */
if (typeof XMLHttpRequest !== 'undefined') {
    XMLHttpRequest.prototype.send = function (this: XMLHttpRequest) {
        queueMicrotask(() => this.dispatchEvent(new ProgressEvent('error')));
    };
}
