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


class MDSplusOkButtons(Gtk.HButtonBox):

    __gtype_name__ = 'MDSplusOkButtons'

    def do_apply(self):
        return MDSplusWidget.doToAll(self.get_toplevel(), "apply")

    def do_reset(self):
        return MDSplusWidget.doToAll(self.get_toplevel(), "reset")

    def closeTop(self):
        self.get_toplevel().destroy()

    def ok_pressed(self, button):
        if self.do_apply():
            self.closeTop()

    def apply_pressed(self, button):
        self.do_apply()

    def reset_pressed(self, button):
        self.do_reset()

    def cancel_pressed(self, button):
        self.closeTop()

    def __init__(self):
        Gtk.HButtonBox.__init__(self)
        ok = Gtk.Button(label="_OK", use_underline=True)
        ok.connect("clicked", self.ok_pressed)
        apply = Gtk.Button(label="_Apply", use_underline=True)
        apply.connect("clicked", self.apply_pressed)
        reset = Gtk.Button(label="_Reset", use_underline=True)
        reset.connect("clicked", self.reset_pressed)
        cancel = Gtk.Button(label="_Cancel", use_underline=True)
        cancel.connect("clicked", self.cancel_pressed)
        self.add(ok)
        self.add(apply)
        self.add(reset)
        self.add(cancel)


GObject.type_register(MDSplusOkButtons)
