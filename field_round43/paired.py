"""One question per event in each panel. A panel never sees a sibling's answers."""
from field_round43 import plates
from study_resources.field_protocol_v1 import free

GROUPS = {
    "open": ("yizhan", 17),
    "small": ("xiaochengtu", 17),
    "forest": ("jiaoshi_yilin", 17),
    "plum": ("meihua", 11),
    "peer1": ("yizhan", 12),
    "peer2": ("yizhan", 8),
    "peer3": ("yizhan", 6),
    "peer4": ("yizhan", 4),
}


class SeriesPanel(free.FreePanel):
    def __init__(self, root):
        method, size = GROUPS[root.name]
        super().__init__(root, plates.Series(method, root.name == "open"), "field-v0.43.0-" + root.name, size)
