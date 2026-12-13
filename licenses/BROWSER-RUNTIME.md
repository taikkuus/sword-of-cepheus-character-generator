# Browser runtime notices

The static site redistributes the following unmodified runtime files. See the pinned download manifest in the source tree at `licenses/pyodide-runtime.json`. The build includes the corresponding notices on the site.

| Component | Version | License and source |
| --- | --- | --- |
| Pyodide | 314.0.8 | [MPL 2.0](browser/pyodide-license.txt) · [matching source, build inputs and distribution instructions](https://github.com/pyodide/pyodide/tree/314.0.8) |
| CPython and standard library | 3.14.2 | [Python Software Foundation and bundled notices](browser/cpython-license.txt) · [CPython source](https://github.com/python/cpython/tree/v3.14.2) |
| Pydantic | 2.12.5 | [MIT](browser/pydantic-license.txt) · [source](https://github.com/pydantic/pydantic/tree/v2.12.5) |
| pydantic-core | 2.41.5 | [MIT](browser/pydantic-core-license.txt) · [matching source, including its Rust dependency lock](https://github.com/pydantic/pydantic-core/tree/v2.41.5) |
| annotated-types | 0.7.0 | [MIT](browser/annotated-types-license.txt) · [distribution source](https://pypi.org/project/annotated-types/0.7.0/) |
| typing-extensions | 4.15.0 | [PSF License](browser/typing-extensions-license.txt) · [distribution source](https://pypi.org/project/typing-extensions/4.15.0/) |
| typing-inspection | 0.4.2 | [MIT](browser/typing-inspection-license.txt) · [distribution source](https://pypi.org/project/typing-inspection/0.4.2/) |

The compiled WebAssembly includes bundled components. See the [Pyodide build definitions](https://github.com/pyodide/pyodide/tree/314.0.8/packages) and [Emscripten 5.0.3 notices](browser/emscripten-license.txt) and [source](https://github.com/emscripten-core/emscripten/tree/5.0.3). Original notices in wheel distributions are retained. Review the final transitive native code inventory before authorizing public distribution.
