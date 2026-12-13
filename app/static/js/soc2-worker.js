"use strict";

const stamp = new URL(self.location.href).searchParams.get("v");
const runtime = new URL(`../../runtime/${stamp}/`, self.location.href);

async function initialize() {
  const {loadPyodide} = await import(new URL("pyodide.mjs", runtime));
  const python = await loadPyodide({indexURL: runtime.href});
  const response = await fetch(new URL("engine.zip", runtime));
  if (!response.ok) throw new Error("Rules archive unavailable");
  await python.loadPackage("pydantic");
  python.unpackArchive(await response.arrayBuffer(), "zip", {extractDir: "/fantasy"});
  python.runPython(`
import sys
sys.path.insert(0, "/fantasy")
from app.soc2_worker import dispatch
  `);
  return python.globals.get("dispatch");
}

const rules = initialize();
rules.then(
  () => self.postMessage({ready: true}),
  error => { console.error("Rules initialization failed", error); self.postMessage({failed: true}); },
);

self.onmessage = async event => {
  const {id, operation, body} = event.data;
  try {
    const dispatch = await rules;
    self.postMessage({id, result: JSON.parse(dispatch(operation, body))});
  } catch (error) {
    console.error("Rules operation failed", error);
    self.postMessage({failed: true});
  }
};
