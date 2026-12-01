# Python 3 / GTK 3 device setup widgets

The optional `MDSplus.widgets` package uses PyGObject and GTK 3. Existing
libglade `.glade` files remain the authored source: the loader converts XML in
memory and never rewrites the file. ACQ196 is the first fully exercised device.
The GUI edits real MDSplus tree records; no simulated backend is substituted.

## Requirements and installation

Use Python 3, NumPy, native MDSplus libraries, GTK 3 and PyGObject. GTK 2 / PyGTK
cannot coexist with this widget package in one process. The core MDSplus import
does not require GTK. Install the optional `widgets` extra from a built MDSplus
Python package, or supply PyGObject through your operating system.

For example, Debian/Ubuntu system-Python dependencies are `python3-gi`,
`gir1.2-gtk-3.0`, `python3-numpy` and, for tests, `python3-pytest`. On macOS,
Homebrew supplies `gtk+3` and `pygobject3`; use the Python interpreter for which
PyGObject is installed. A separately chosen interpreter needs its own PyGObject
installation. Use the normal MDSplus build/setup environment for library lookup,
TDI paths and generated Python files; importing an unbuilt source tree is not a
replacement for generating `compound.py`, `mdsExceptions.py` and `_version.py`.

## Launching an existing device

A standalone process owns GTK on its main thread:

```sh
python -m MDSplus.widgets TREE SHOT '\TOP:DEVICE'
```

Use the usual tree-path environment variable and `MDS_PYDEVICE_PATH` for your
installation. The device class's module directory must contain its existing
`CLASSNAME.glade` file. The launcher opens a normal writable tree and edits
records only when the user applies changes; it does not run acquisition methods.

The equivalent Python workflow is:

```python
from MDSplus import Tree, Device

with Tree('experiment', -1) as tree:
    device = Device(tree.getNode('\\TOP:DEVICE'))
    device.dw_setup()
    Device.waitForSetups()
```

`dw_setup()` / `DW_SETUP` retains its success-status return value. **It no longer
starts a GTK worker thread.** Call it on the main thread; standalone callers must
call `waitForSetups()` once after opening their windows. A host GTK application
uses its own main loop instead. Worker-thread calls fail explicitly. Launch a
separate setup process when a host application cannot give GTK its main thread.
`waitForSetups()` rejects nesting inside an existing GTK loop. Closing the last
window opened by `dw_setup()` quits its standalone loop. The public
`wait_for_setups()` and `setup_window_closed(window)` functions provide the same
lifecycle for callers of `load_device_setup()`; connect the latter to `destroy`.
Closing a setup does not quit an embedding application's own GTK loop.

## Public loading API

```python
from MDSplus.widgets import load_device_setup

window = load_device_setup('ACQ196.glade', device, root_id='acq196')
window.show_all()  # Your GTK application owns the main loop.
```

`load_device_setup(filename, device_node, root_id=None, handlers=None)` returns a
`Gtk.Window`. Omit `root_id` only when exactly one window is declared. The window
retains its builder as `window.setup_builder`; retrieve original object IDs with
`get_object()`. It retains `device_node` for node binding. Loading resolves and
resets fields without storing tree records. Conversion, construction or binding
failures raise `GladeCompatibilityError`, with the source filename, and destroy
partially loaded windows. Thread ownership and missing displays raise
`RuntimeError` before constructing widgets.

For XML-declared signals, pass a dictionary from handler names to callables.
Missing handlers are errors rather than silently disconnected controls. The
shipped forms, including ACQ196, have no XML-declared signals: their widgets
connect their own callbacks.

`convert_glade(xml: str) -> str` returns converted GtkBuilder XML. Native
GtkBuilder XML is accepted as input too. Unsupported legacy XML elements,
ambiguous duplicate IDs, out-of-range integer properties and duplicate
properties fail explicitly. GtkBuilder
validates widget classes and properties during loading. The converter supports
legacy containers and packing, tooltips and text choices. Duplicate unreferenced
layout IDs are disambiguated in the converted copy; MDSplus binding IDs and
referenced IDs must be unique. Blank option values and expression whitespace
remain intact.

This is runtime compatibility. The old GTK 2 Glade editor Python adaptors are
removed; the retained historical `mdsplusWidgets.xml` catalog does not provide
Python 3 designer integration. Existing files can continue to be maintained by
their old authoring tools or as XML. GTK 3 still supplies the legacy table and
box classes used by these layouts, although some APIs are deprecated.

## Record and editor behavior

Existing MDSplus class names, GType names and camelCase properties are retained.
Original IDs such as `:clock_out` explicitly become widget binding names;
`nidOffset` remains supported. Expressions compile against the owning window's
tree, including popup editors, rather than a process-default tree. `<DEVTOP>`
references resolve separately for each device window.

The digitizer widget supports channel on/off, start/end indices, optional
increment, and optional `vinNidOffset` input-range entries (default disabled).
ACQ196 uses 96 channels and four nodes per channel. ACQ216_FTP's existing form
uses the optional VIN field and five nodes per channel. No device names or node
layout constants are embedded in the shared loader. Manually constructed
channel widgets now consistently default to eight channels and four nodes per
channel; the previous constructor/schema defaults disagreed, and a stride of
three overlapped the default end-index node with the next channel. Explicit
Glade configurations retain their values. Offsets outside a channel stride are
rejected before constructing or writing channel fields.

Computed choices open an expression popup. Action/task/dispatch/range/window
editors round-trip structured values. Unexposed Action fields are preserved;
non-sequential dispatches and methods/routines with more than eight arguments
remain expression-editable instead of being truncated by a smaller form.
Popup Cancel restores the value and node-state selection from popup entry;
Reset rereads the stored value. Tags in the descriptor popup are read-only.
The normal popup Close/OK accepts edits for the form's later Apply.

Apply stops at the first failed field; OK remains open on failure. Writes are
sequential, **not transactional**: earlier fields can already have been stored.
Correct the reported error or Reset to inspect the stored state. Read failures
other than missing records are propagated, not displayed as empty fields.
A small `String` descriptor fix uses UTF-8 byte lengths so non-ASCII expressions
and text are not truncated at the native-library boundary.

## Verification

From a built source checkout with its MDSplus runtime environment active:

```sh
python -m pip install pytest
python -m pytest testing/gtk3 -v
# Headless Linux with GTK 3 installed:
xvfb-run -a python -m pytest testing/gtk3 -v
```

The tests require a display and real native libraries; missing requirements are
failures, not mock fallbacks. They create disposable local trees and never arm,
trigger or read acquisition hardware. The standalone GTK main loop is exercised
in a separate application process to isolate process-global GTK lifecycle state.
The core scalar/decompile checks can also be run with:

```sh
python python/MDSplus/tests/data_case.py scalars decompile
```

Initial verification used Python 3.14.3, PyGObject 3.58.1 and GTK 3.24.52 on
macOS with locally built MDSplus native libraries. ACQ196 field/channel bindings,
choices, Unicode, actions, popup Cancel, Apply/Reset, failure propagation and
multiple devices/trees are covered. All nine shipped Glade forms are checked for
unchanged-file construction; ACQ216_FTP VIN is additionally round-tripped.
GTK layout deprecations remain. Linux/Windows execution, binary distribution
builds and real device acquisition are not verified by these tests. Acquisition
support modules retain their separate Python 3 migration needs.
