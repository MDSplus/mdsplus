#
# Copyright (c) 2017, Massachusetts Institute of Technology All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.
#
# Redistributions in binary form must reproduce the above copyright notice, this
# list of conditions and the following disclaimer in the documentation and/or
# other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
#

from ._gtk import Gtk
import traceback
import os
import sys
from MDSplus import TreeNode, TreeNODATA


def compile_expression(widget, text):
    """Compile using the form's tree, never an unrelated process default."""
    from MDSplus import Data
    top = widget.get_toplevel()
    tree = getattr(top, 'setup_tree', None)
    if tree is None and hasattr(top, 'device_node'):
        tree = top.device_node.tree
    return Data.compile(text, tree=tree) if tree is not None else Data.compile(text)


class MDSplusWidget(object):

    def __init__(self):
        self.putOnApply = True
        self.nidOffset = -1

    @classmethod
    def doToAll(cls, obj, method):
        if hasattr(obj, "get_children"):
            for child in obj.get_children():
                if not cls.doToAll(child, method):
                    return False
                if isinstance(child, MDSplusWidget):
                    try:
                        if getattr(child, method)() is False:
                            return False
                    except Exception:
                        traceback.print_exc()
                        return False
        return True

    def startTimer(self):
        self._timer = os.times()

    def getTimer(self):
        now = os.times()
        return (now[0]-self._timer[0], now[4]-self._timer[4])

    def reset(self):
        pass

    def getRecord(self):
        try:
            return self.node.record
        except TreeNODATA:
            return None

    def setRecord(self, value):
        self.node.record = value

    record = property(getRecord, setRecord)

    def originalPartNames(self):
        devnode = self.devnode
        if not hasattr(devnode, 'original_part_names'):
            devnode.original_part_names = dict()
            devnodes = devnode.conglomerate_nids
            for node in devnodes:
                devnode.original_part_names[str(
                    node.original_part_name)] = node.conglomerate_elt-1
        return devnode.original_part_names

    def setNidOffset(self):
        try:
            node = self.devnode.tree.getNode(
                str(self.devnode)+self.get_name().upper())
            self.nidOffset = node.conglomerate_elt-1
        except:
            try:
                self.nidOffset = self.originalPartNames()[self.get_name().upper()]
            except Exception:
                raise(AttributeError(
                    "Was unable to find a node or original part name of /%s/ in the conglomerate" % (self.get_name().upper(),)))

    def getDevNode(self):
        try:
            return self.get_toplevel().device_node
        except AttributeError:
            if self.get_parent() and isinstance(self.get_parent(), MDSplusWidget):
                return self.get_parent().getDevNode()
            else:
                raise(AttributeError(
                    "Top level window must have a device_node attribute of type TreeNode which is element of the device."))
    devnode = property(getDevNode)

    def getNode(self):
        try:
            return self._node
        except:
            try:
                devnode = self.get_toplevel().device_node
            except AttributeError:
                raise(AttributeError(
                    "Top level window must have a device_node attribute of type TreeNode which is element of the device."))
            if not hasattr(self, "nidOffset") or self.nidOffset is None or self.nidOffset < 0:
                self.setNidOffset()
            self._node = TreeNode(
                devnode.nid_number-devnode.conglomerate_elt+1+self.nidOffset, devnode.tree)
            return self._node

    def setNode(self, value):
        self._node = value

    node = property(getNode, setNode)

    def do_set_property(self, pspec, value):
        # Keep the legacy camelCase Python attributes used by existing callers.
        self.__dict__[pspec.name] = value

    def do_get_property(self, pspec):
        value = self.__dict__.get(pspec.name, pspec.default_value)
        if pspec.name == 'values' and isinstance(value, list):
            return '\n'.join(value)
        return value

    def apply(self):
        if self.putOnApply:
            value = self.value
            try:
                if self.node.compare(value) != 1:
                    self.node.record = value
                self.reset()
            except Exception:
                self.popupError(sys.exc_info())
                raise
        return True

    def handleReset(self, obj, top):
        if self.get_toplevel() == top:
            self.reset()

    def handleApply(self, obj, top):
        if self.get_toplevel() == top:
            self.apply()

    def errorWindow(self, msg):
        window = Gtk.Dialog(title="Error")
        window.set_modal(True)
        text = Gtk.Label(label=msg)
        button = Gtk.Button(label="_Close", use_underline=True)
        button.connect("clicked", self.closeErrorWindow)
        window.get_content_area().add(text)
        window.get_content_area().add(button)
        window.show_all()

    def closeErrorWindow(self, button):
        button.get_toplevel().destroy()

    def popupError(self, msg):
        if 'TreeINVDTPUSG' in str(msg):
            msg = "Invalid data type for a %s node" % (
                self.node.usage.lower(),)
        self.errorWindow(("Error writing to node: %s\n" +
                          "Error message is:      %s") % (self.node.node_name, msg))
