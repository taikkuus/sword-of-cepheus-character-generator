"use strict";

globalThis.fantasyRules = (() => {
  const url = new URL("./soc2-worker.js", document.currentScript.src);
  url.search = new URL(document.currentScript.src).search;
  const message = "The browser rules engine could not finish. Your saved progress was kept. Try again.";
  let worker;
  let ready;
  let sequence = 0;
  const pending = new Map();

  function reset() {
    worker?.terminate();
    worker = undefined;
    ready = undefined;
    for (const finish of pending.values()) finish.reject(new Error(message));
    pending.clear();
  }

  function deferred(id, milliseconds) {
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(reset, milliseconds);
      pending.set(id, {
        resolve: result => { clearTimeout(timeout); resolve(result); },
        reject: error => { clearTimeout(timeout); reject(error); },
      });
    });
  }

  function connect() {
    if (ready) return ready;
    const connection = new Worker(url, {type: "module"});
    worker = connection;
    ready = deferred(0, 90000);
    connection.onmessage = ({data}) => {
      if (worker !== connection) return;
      if (data.failed) {
        reset();
        return;
      }
      const id = data.ready ? 0 : data.id;
      const finish = pending.get(id);
      if (!finish) return;
      pending.delete(id);
      if (data.ready || data.result.ok) finish.resolve(data.result?.value);
      else {
        const error = new Error(data.result.detail);
        error.status = data.result.status;
        finish.reject(error);
      }
    };
    connection.onerror = connection.onmessageerror = () => {
      if (worker === connection) reset();
    };
    return ready;
  }

  async function request(operation, payload) {
    const body = JSON.stringify(payload);
    if (new TextEncoder().encode(body).byteLength > 1048576) {
      const error = new Error("This character exceeds the request size limit.");
      error.status = 413;
      throw error;
    }
    await connect();
    const id = ++sequence;
    const result = deferred(id, 30000);
    try { worker.postMessage({id, operation, body}); }
    catch { reset(); }
    return result;
  }

  return {connect, request};
})();
