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

from ._gtk import Gtk, GObject

from .mdspluswidget import MDSplusWidget
from .mdsplusxdbox import MDSplusXdBox
from .mdspluserrormsg import MDSplusErrorMsg
import sys


class props(object):
    __gproperties__ = {
        'putOnApply': (GObject.TYPE_BOOLEAN, 'putOnApply', 'put when apply button pressed', True, GObject.ParamFlags.READWRITE),
        'nidOffset': (GObject.TYPE_INT, 'nidOffset', 'Offset of nid in tree', -1, 100000, -1, GObject.ParamFlags.READWRITE),
    }


class MDSplusXdBoxButtonWidget(props, MDSplusWidget, Gtk.Button):

    __gtype_name__ = 'MDSplusXdBoxButtonWidget'
    __gproperties__ = props.__gproperties__

    def reset(self):
        if not hasattr(self, 'xdbox'):
            self.xdbox = MDSplusXdBox(node=self.node)
            self.xdbox.set_transient_for(self.get_toplevel())
            self.xdbox.set_destroy_with_parent(True)
            self.xdbox.connect("delete-event", lambda window, event: window.hide_on_delete())
            self.xdbox.putOnApply = False
        self.xdbox.do_redo(None)

    def apply(self):
        if self.putOnApply:
            try:
                if self.node.compare(self.xdbox.value) != 1:
                    self.node.record = self.xdbox.value
                self.reset()
            except Exception:
                MDSplusErrorMsg('Error storing value', 'Error storing value in to %s\n\n%s' % (
                    self.node.minpath, sys.exc_info()))
                raise

    def popupXd(self, button):
        try:
            self.xdbox.node = self.getNode()
        except:
            pass
        self.xdbox.show()

    def __init__(self):
        Gtk.Button.__init__(self)
        MDSplusWidget.__init__(self)
        self.connect("clicked", self.popupXd)


GObject.type_register(MDSplusXdBoxButtonWidget)
