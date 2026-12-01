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


class props(object):
    __gproperties__ = {
        'nidOffset': (GObject.TYPE_INT, 'nidOffset', 'Offset of nid in tree', -1, 100000, -1, GObject.ParamFlags.READWRITE),
        'useFullPath': (GObject.TYPE_BOOLEAN, 'useFullPath', 'display full path', False, GObject.ParamFlags.READWRITE),
    }


class MDSplusPathWidget(props, MDSplusWidget, Gtk.Label):

    __gtype_name__ = 'MDSplusPathWidget'
    __gproperties__ = props.__gproperties__

    def reset(self):
        if self.useFullPath:
            path = str(self.node.fullpath)
        else:
            path = str(self.node.minpath)
        self.set_label(path)

    def __init__(self):
        Gtk.Label.__init__(self)
        MDSplusWidget.__init__(self)
        self.useFullPath = False


GObject.type_register(MDSplusPathWidget)
