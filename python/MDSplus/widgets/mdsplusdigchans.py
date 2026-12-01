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
from MDSplus import TreeNode, TreeNODATA


class props(object):
    __gproperties__ = {
        'putOnApply': (GObject.TYPE_BOOLEAN, 'putOnApply', 'put when apply button pressed', True, GObject.ParamFlags.READWRITE),
        'nidOffset': (GObject.TYPE_INT, 'nidOffset', 'Offset of nid in tree', -1, 100000, -1, GObject.ParamFlags.READWRITE),
        'numChannels': (GObject.TYPE_INT, 'numChannels', 'number of channels', 1, 1000, 8, GObject.ParamFlags.READWRITE),
        'nodesPerChannel': (GObject.TYPE_INT, 'nodesPerChannel', 'number of nodes per digitizer channel', 3, 1000, 4, GObject.ParamFlags.READWRITE),
        'dataNidOffset': (GObject.TYPE_INT, 'dataNidOffset', 'nid offset to digitizer channel data node', 0, 1000, 1, GObject.ParamFlags.READWRITE),
        'startIdxNidOffset': (GObject.TYPE_INT, 'startIdxNidOffset', 'nid offset to digitizer channel startIdx node', 0, 1000, 2, GObject.ParamFlags.READWRITE),
        'endIdxNidOffset': (GObject.TYPE_INT, 'endIdxNidOffset', 'nid offset to digitizer channel endIdx node', 0, 1000, 3, GObject.ParamFlags.READWRITE),
        'incNidOffset': (GObject.TYPE_INT, 'incNidOffset', 'nid offset to digitizer channel increment node', -1, 1000, -1, GObject.ParamFlags.READWRITE),
        'vinNidOffset': (GObject.TYPE_INT, 'vinNidOffset', 'nid offset to channel input range', -1, 1000, -1, GObject.ParamFlags.READWRITE),
    }


class MDSplusDigChansWidget(props, MDSplusWidget, Gtk.ScrolledWindow):

    __gtype_name__ = 'MDSplusDigChansWidget'

    __gproperties__ = props.__gproperties__

    def resetPart(self, channel, field):
        try:
            channel[field].set_text(
                str(channel[field+'Node'].record.decompile()))
        except TreeNODATA:
            channel[field].set_text('')

    def channel_fields(self):
        fields = [('startIdx', 'StartIdx', self.startIdxNidOffset),
                  ('endIdx', 'EndIdx', self.endIdxNidOffset)]
        if self.incNidOffset >= 0:
            fields.append(('inc', 'Increment', self.incNidOffset))
        if self.vinNidOffset >= 0:
            fields.append(('vin', 'VIN', self.vinNidOffset))
        return fields

    def reset(self):
        if not hasattr(self, 'channels'):
            self.setupChannels()
        for channel in self.channels:
            channel['on'].set_active(channel['dataNode'].on)
            for field, label, offset in self.channel_fields():
                self.resetPart(channel, field)
            channel['path'].set_label(str(channel['dataNode'].minpath))

    def applyPart(self, channel, field, idx):
        value = channel[field].get_text()
        if value == '':
            value = None
        else:
            try:
                value = compile_expression(self, value)
            except Exception:
                MDSplusErrorMsg('Invalid value', 'Error compiling %s for channel %d\n\n%s\n\n%s' % (
                    field, idx, value, sys.exc_info()))
                raise
        try:
            if channel[field+'Node'].compare(value) != 1:
                channel[field+'Node'].record = value
        except Exception:
            MDSplusErrorMsg('Error storing value', 'Error storing value %s for channel %d\n\n%s' % (
                field, idx, sys.exc_info()))
            raise

    def apply(self):
        if self.putOnApply:
            idx = 0
            for channel in self.channels:
                idx = idx+1
                if channel['dataNode'].on != channel['on'].get_active():
                    try:
                        channel['dataNode'].on = channel['on'].get_active()
                    except Exception:
                        if channel['on'].get_active():
                            state = 'on'
                        else:
                            state = 'off'
                        MDSplusErrorMsg('Error setting node on/off state', 'Error turning node %s %s\n\n%s' % (
                            channel['dataNode'].minpath, state, sys.exc_info()))
                        raise
                for field, label, offset in self.channel_fields():
                    self.applyPart(channel, field, idx)

    def adj_changed(self, adj):
        newstep = adj.get_upper()/self.numChannels
        if adj.get_step_increment() != newstep:
            adj.set_step_increment(newstep)

    def setupChannels(self):
        fields = self.channel_fields()
        offsets = [self.dataNidOffset] + [offset for field, label, offset in fields]
        if not 1 <= self.numChannels <= 1000 or any(
                offset < 0 or offset >= self.nodesPerChannel for offset in offsets):
            raise ValueError('Invalid channel count or node offsets for %s' % self.get_name())
        for child in self.table.get_children():
            child.destroy()
        columns = len(fields) + 3
        self.table.resize(self.numChannels + 1, columns)
        headers = ['', 'On'] + [label for field, label, offset in fields] + ['Path']
        for column, label in enumerate(headers):
            self.table.attach(Gtk.Label(label=label), column, column + 1, 0, 1, 0, 0, 10, 0)
        self.channels = []
        for chan in range(self.numChannels):
            channel = {'number': Gtk.Label(label=str(chan + 1)),
                       'on': Gtk.CheckButton(), 'path': Gtk.Label()}
            self.channels.append(channel)
            self.table.attach(channel['number'], 0, 1, chan + 1, chan + 2, 0, 0, 10, 0)
            self.table.attach(channel['on'], 1, 2, chan + 1, chan + 2, 0, 0, 10, 0)
            base = self.node.nid_number + chan * self.nodesPerChannel
            channel['dataNode'] = TreeNode(base + self.dataNidOffset, self.node.tree)
            for column, (field, label, offset) in enumerate(fields, 2):
                channel[field] = Gtk.Entry()
                channel[field + 'Node'] = TreeNode(base + offset, self.node.tree)
                self.table.attach(channel[field], column, column + 1, chan + 1, chan + 2,
                                  Gtk.AttachOptions.EXPAND | Gtk.AttachOptions.FILL, 0, 10, 0)
            self.table.attach(channel['path'], columns - 1, columns, chan + 1, chan + 2, 0, 0, 10, 0)
        self.show_all()

    def __init__(self):
        Gtk.ScrolledWindow.__init__(self)
        MDSplusWidget.__init__(self)
        self.numChannels = 8
        self.nodesPerChannel = 4
        self.dataNidOffset = 1
        self.startIdxNidOffset = 2
        self.endIdxNidOffset = 3
        self.incNidOffset = -1
        self.vinNidOffset = -1
        self.table = Gtk.Table(homogeneous=False)
        self.table.set_row_spacings(0)
        self.add(self.table)
        self.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.ALWAYS)
        adj = self.get_vadjustment()
        if adj is not None:
            adj.connect("changed", self.adj_changed)

    def show(self):
        self.show_all()


GObject.type_register(MDSplusDigChansWidget)
