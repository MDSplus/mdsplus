# GTK 3 widget port: acceptance and critical review

## Acceptance criteria

| Criterion | Evidence / disposition |
| --- | --- |
| Existing Glade sources remain unchanged | No `.glade` changes; ACQ196 hash and before/after bytes checked. All nine shipped forms construct through conversion. |
| Shared widgets run on Python 3 / GTK 3 | All exported widget classes construct and expose their GObject properties. Actual ACQ196 window rendered and visually inspected. |
| ACQ196 binds the correct nodes | Every declarative bound widget and all 96 channel data/start/end/increment nodes are checked against the real device definition. |
| Expressions and choices preserve semantics | Native round trips cover Unicode, empty values, Computed edits, `<DEVTOP>` references, two devices and two simultaneously open trees. |
| Structured editors preserve records | Range, Window, Method, Routine, sequential/non-sequential Dispatch and Action values round-trip; Action fields outside the displayed form survive. Large argument lists use the expression editor. |
| Apply / Reset / Cancel and failures behave honestly | Invalid expressions and protected-node writes keep OK open; channel/action failures propagate; stale action restoration and popup Cancel regressions covered. |
| Threading and host integration are explicit | Worker loads reject; standalone loop starts/closes in a fresh process; closing a setup does not stop an embedding host loop. |
| Packaging includes new modules | Debian/RPM manifests updated, wheel built and loader/launcher modules and PyGObject extra inspected. |

## Separate adversarial pass

The pass revisited the original requirements and exercised alternate paths,
rather than only checking that the ACQ196 window appeared. Findings resolved:

- GtkBuilder IDs are not widget names: restore the original binding names.
- Libglade tolerated duplicate decorative IDs: disambiguate only unreferenced
  layout widgets, reject ambiguous IDs and never rename MDSplus bindings.
- Implicit compilation context broke device references when multiple trees were
  open: compile through the owning form/popup tree context.
- Native scalar descriptors counted Unicode characters instead of encoded bytes:
  correct byte lengths, round-trip non-ASCII serialization, reject overflow.
- Channel and action editors could swallow write errors: propagate failure and
  stop Apply; do not promise transactional writes.
- Popup action reset could restore an older record after a successful write:
  reread stored records; cover Apply/Reset/Apply and popup Cancel separately.
- Undefined and value-only descriptor popups had broken initialization/selection:
  round-trip them, including unsupported structured variations via expressions.
- Dispatch completion used the wrong attribute and Action discarded hidden
  fields: correct completion compilation and retain the hidden fields.
- The exposed XdBox property schema was not registered: register and exercise all
  exported widgets' properties.
- Default channel strides overlapped a default field: use consistent defaults,
  reject out-of-stride offsets before rebuilding the table. Explicit Glade
  properties retain their values.
- Legacy tooltip properties and ACQ216_FTP's VIN field were incompatible: map
  tooltips and implement optional input-range fields, with a real-tree test.
- Closing a device could stop an embedding application's GTK loop: move lifecycle
  handling behind public widget APIs and quit only an owned standalone loop.
- Out-of-range integer properties could silently become GObject defaults:
  validate numeric schema bounds before constructing widgets.
- XML-declared signals could otherwise be silently ignored: require explicit
  callable handlers and test connection; the shipped forms do not need them.

The implementation remains in MDSplus's optional widget layer. Core `Device`
entry points call deliberately exported lifecycle/loading APIs, not private GTK
helpers. ACQ196/ACQ216 schema details occur only in tests and existing device
packages. There is no MDSX dependency, baked-in deployment configuration,
credential use, simulated backend or acquisition operation.

## Verification environment and limits

Verified with Python 3.14.3, GTK 3.24.52, PyGObject 3.58.1, NumPy 2.4.4 and local
MDSplus native libraries on macOS. Generated compound and exception bindings
were regenerated from this source. Tests use temporary local trees. The native
libraries were reused from an existing local build; a complete native rebuild
and native-version compatibility matrix were not performed.

Checks: `python -m pytest testing/gtk3 -q`, the existing
`data_case.py scalars decompile` checks, Ruff `E9,F` over the widget/test package,
`compileall`, `git diff --check`, and a Python wheel build/contents inspection.
See the change's final completion report for the final test count and commit.

The standalone main-loop tests run in fresh processes because GTK main-loop
and native backend lifecycle state are process-global. A macOS GTK assertion
appeared when the standalone shutdown test was mixed with later widget tests
in the same process; isolation resolved the suite. Repeated standalone
start/stop cycles within a single long-lived process are not established by
this verification. Use one main loop, an existing host loop, or separate setup
processes as documented.

GTK deprecation warnings remain for the legacy layout API. The local GTK
installation also emitted a missing symbolic-SVG loader warning during preview;
the window rendered and its controls were visible. Full Debian/RPM/Windows
binary builds and Linux/Windows GUI execution remain unverified. Glade designer
integration is not ported. Device acquisition methods remain outside this GUI
port and still require separate Python 3 verification before operating hardware.

Before merging: obtain upstream review of the main-thread migration contract,
confirm target-platform packaging/runtime availability, and run the suite on
those target platforms. Nothing is merged or deployed by this change.
