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

from .mdspluswidget import compile_expression
from ._gtk import Gtk, GObject
import sys

from .mdspluswidget import MDSplusWidget
from .mdspluserrormsg import MDSplusErrorMsg


class propsExpr(object):
    __gproperties__ = {
        'putOnApply': (GObject.TYPE_BOOLEAN, 'putOnApply', 'put when apply button pressed', True, GObject.ParamFlags.READWRITE),
        'nidOffset': (GObject.TYPE_INT, 'nidOffset', 'Offset of nid in tree', -1, 100000, -1, GObject.ParamFlags.READWRITE),
    }


class propsExprField(object):
    __gproperties__ = {
        'putOnApply': (GObject.TYPE_BOOLEAN, 'putOnApply', 'put when apply button pressed', True, GObject.ParamFlags.READWRITE),
        'nidOffset': (GObject.TYPE_INT, 'nidOffset', 'Offset of nid in tree', -1, 100000, -1, GObject.ParamFlags.READWRITE),
    }


class MDSplusExprFieldWidget(propsExprField, MDSplusWidget, Gtk.Entry):

    __gtype_name__ = 'MDSplusExprFieldWidget'

    __gproperties__ = propsExprField.__gproperties__

    def __init__(self):
        Gtk.Entry.__init__(self)
        MDSplusWidget.__init__(self)

    def reset(self):
        record = self.record
        self.set_text(record.decompile() if record is not None else "")

    def getValue(self):
        if self.get_text() == "":
            return None
        else:
            try:
                return compile_expression(self, self.get_text())
            except Exception:
                MDSplusErrorMsg('Invalid value', 'Invalid value specified.\n\n%s\n\n%s' % (
                    self.get_text(), sys.exc_info()))
                raise

    value = property(getValue)


GObject.type_register(MDSplusExprFieldWidget)


class MDSplusExprWidget(propsExpr, MDSplusWidget, Gtk.ScrolledWindow):

    __gtype_name__ = 'MDSplusExprWidget'
    __gproperties__ = propsExpr.__gproperties__

    def get_text(self):
        return self.buffer.get_text(self.buffer.get_start_iter(), self.buffer.get_end_iter(), True)

    def set_text(self, text):
        self.buffer.set_text(text)

    def reset(self):
        record = self.record
        self.set_text(record.decompile() if record is not None else "")

    def getValue(self):
        if self.get_text() == "":
            return None
        else:
            try:
                return compile_expression(self, self.get_text())
            except Exception:
                MDSplusErrorMsg('Invalid value', 'Invalid value specified.\n\n%s\n\n%s' % (
                    self.get_text(), sys.exc_info()))
                raise

    value = property(getValue)

    def __init__(self):
        Gtk.ScrolledWindow.__init__(self)
        MDSplusWidget.__init__(self)
        tv = Gtk.TextView()
        tv.set_wrap_mode(Gtk.WrapMode.WORD)
        self.buffer = tv.get_buffer()
        self.add(tv)


GObject.type_register(MDSplusExprWidget)
