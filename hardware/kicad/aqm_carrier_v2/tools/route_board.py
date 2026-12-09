"""Grid router for the carrier board (no Java / Freerouting needed).

    D:\\KiCad\\bin\\python.exe tools\\route_board.py aqm_carrier_v2.kicad_pcb

Removes every existing track and via, then routes all nets again:
power nets first (1.0 mm), then +3V3 / VOC_VCC (0.5 mm), signals (0.3 mm),
and finally GND as a tree of 0.5 mm tracks (the GND pours come on top).
Clearance 0.25 mm. Design rules are not touched; the result has to pass
KiCad's own DRC afterwards.
"""

import heapq
import math
import sys

import pcbnew

BOARD_X, BOARD_Y, BOARD_W, BOARD_H, CORNER_R = 100.0, 60.0, 100.0, 80.0, 3.0
EDGE_GAP = 0.6            # copper to board edge
CLEARANCE = 0.25
H = 0.3175                # field resolution; routing nodes are every second sample
POWER = {"+12V_IN", "+12V_F", "+12V", "+5V", "+5V_ESP"}
MEDIUM = {"+3V3", "VOC_VCC", "GND"}
WIDTH_POWER, WIDTH_MEDIUM, WIDTH_SIGNAL = 1.0, 0.5, 0.3
VIA = {True: (1.2, 0.6), False: (0.8, 0.4)}      # power / other: diameter, drill
VIA_COST, BACK_LAYER_FACTOR = 14.0, 1.4
# antenna keep-out, board-relative (x1, y1, x2, y2): between the two header rows
KEEPOUT = (47.4, 0.0, 66.9, 8.6)
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)

NX, NY = int(round(BOARD_W / H)) + 1, int(round(BOARD_H / H)) + 1
INF = 1e9


class Field:
    """Per sample: distance to the nearest copper (and its net), and to the
    nearest copper of any other net."""

    def __init__(self):
        n = NX * NY
        self.d1 = [INF] * n
        self.n1 = [None] * n
        self.d2 = [INF] * n

    def add(self, net, bbox, dist):
        x1, y1, x2, y2 = bbox
        reach = 1.4
        i1, i2 = max(0, int((x1 - reach) / H)), min(NX - 1, int((x2 + reach) / H) + 1)
        j1, j2 = max(0, int((y1 - reach) / H)), min(NY - 1, int((y2 + reach) / H) + 1)
        d1, n1, d2 = self.d1, self.n1, self.d2
        for j in range(j1, j2 + 1):
            y = j * H
            row = j * NX
            for i in range(i1, i2 + 1):
                d = dist(i * H, y)
                if d > reach:
                    continue
                k = row + i
                if n1[k] == net:
                    if d < d1[k]:
                        d1[k] = d
                elif d < d1[k]:
                    d2[k] = d1[k]
                    d1[k], n1[k] = d, net
                elif d < d2[k]:
                    d2[k] = d

    def free(self, k, net, need):
        if self.n1[k] == net:
            return self.d2[k] >= need
        return self.d1[k] >= need


def rect_dist(cx, cy, hx, hy):
    def f(x, y):
        dx, dy = abs(x - cx) - hx, abs(y - cy) - hy
        if dx <= 0 and dy <= 0:
            return max(dx, dy)
        return math.hypot(max(dx, 0), max(dy, 0))
    return f


def circle_dist(cx, cy, r):
    return lambda x, y: math.hypot(x - cx, y - cy) - r


def segment_dist(ax, ay, bx, by, half):
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy

    def f(x, y):
        t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / length2))
        return math.hypot(x - ax - t * dx, y - ay - t * dy) - half
    return f


def edge_dist(x, y):
    """Distance from a sample to the forbidden border strip."""
    d = min(x, BOARD_W - x, y, BOARD_H - y)
    cx = CORNER_R if x < CORNER_R else BOARD_W - CORNER_R if x > BOARD_W - CORNER_R else None
    cy = CORNER_R if y < CORNER_R else BOARD_H - CORNER_R if y > BOARD_H - CORNER_R else None
    if cx is not None and cy is not None:
        d = CORNER_R - math.hypot(x - cx, y - cy)
    return d - (EDGE_GAP - CLEARANCE)


def mm(v):
    return pcbnew.ToMM(v)


def pad_shape(pad):
    try:
        return pad.GetShape(pcbnew.F_Cu)
    except TypeError:
        return pad.GetShape()


class Pad:
    def __init__(self, pad, ref):
        self.ref, self.number, self.net = ref, pad.GetNumber(), pad.GetNetname()
        pos = pad.GetPosition()
        self.x, self.y = mm(pos.x) - BOARD_X, mm(pos.y) - BOARD_Y
        box = pad.GetBoundingBox()
        self.hx, self.hy = mm(box.GetWidth()) / 2, mm(box.GetHeight()) / 2
        self.bx = mm(box.GetX()) - BOARD_X + self.hx
        self.by = mm(box.GetY()) - BOARD_Y + self.hy
        self.npth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        drill = pad.GetDrillSize()
        self.drill = max(mm(drill.x), mm(drill.y))
        circle = pad_shape(pad) == pcbnew.PAD_SHAPE_CIRCLE or self.npth
        if circle:
            r = max(self.hx, self.hy, self.drill / 2 if self.npth else 0)
            self.dist = circle_dist(self.bx, self.by, r)
        else:
            self.dist = rect_dist(self.bx, self.by, self.hx, self.hy)
        self.bbox = (self.bx - self.hx, self.by - self.hy, self.bx + self.hx, self.by + self.hy)
        self.name = f"{ref}.{self.number}"

    def nodes(self):
        """Routing nodes (even samples) inside the pad copper."""
        out = []
        i1, i2 = int((self.bbox[0]) / H), int((self.bbox[2]) / H) + 1
        j1, j2 = int((self.bbox[1]) / H), int((self.bbox[3]) / H) + 1
        for j in range(j1, j2 + 1):
            for i in range(i1, i2 + 1):
                if i % 2 == 0 and j % 2 == 0 and self.dist(i * H, j * H) <= -0.05:
                    out.append((i, j))
        if not out:
            out.append((2 * round(self.x / (2 * H)), 2 * round(self.y / (2 * H))))
        out.sort(key=lambda n: math.hypot(n[0] * H - self.x, n[1] * H - self.y))
        return out


# the eight directions in angular order, so a turn is an index difference
# A diagonal step costs more than the two straight steps it replaces, so
# tracks run horizontally and vertically and diagonals stay short chamfers.
MOVES = [(2, 0, 1.0), (2, 2, 2.2), (0, 2, 1.0), (-2, 2, 2.2),
         (-2, 0, 1.0), (-2, -2, 2.2), (0, -2, 1.0), (2, -2, 2.2)]
TURN_COST = [0.0, 1.5, 4.0, 8.0, 10.0]     # by 0, 45, 90, 135, 180 degrees


class Router:
    def __init__(self, board):
        self.board = board
        self.fields = [Field(), Field()]
        self.pads = []
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                self.pads.append(Pad(pad, fp.GetReference()))
        fake = 0
        for layer in (0, 1):
            f = self.fields[layer]
            f.add("#edge", (0, 0, BOARD_W, BOARD_H), edge_dist)
            x1, y1, x2, y2 = KEEPOUT
            f.add("#keepout", KEEPOUT, rect_dist((x1 + x2) / 2, (y1 + y2) / 2, (x2 - x1) / 2, (y2 - y1) / 2))
            for p in self.pads:
                fake += 1
                f.add(p.net if p.net and not p.npth else f"#none{fake}", p.bbox, p.dist)
        self.reserve_gnd_spokes()
        self.gnd_points = []
        self.tracks = 0
        self.vias = 0
        self.length = 0.0
        self.failed = []

    def reserve_gnd_spokes(self):
        """Keeps other nets out of short arms around every GND pad, so the GND
        pour can reach the pad with at least two thermal spokes."""
        arm, half = 1.5, 0.45
        others = [p for p in self.pads if p.net != "GND"]
        for p in self.pads:
            if p.net != "GND" or p.npth:
                continue
            x1, y1, x2, y2 = p.bbox
            for box in ((x2, p.by - half, x2 + arm, p.by + half), (x1 - arm, p.by - half, x1, p.by + half),
                        (p.bx - half, y2, p.bx + half, y2 + arm), (p.bx - half, y1 - arm, p.bx + half, y1)):
                if any(box[0] - 0.7 < o.bbox[2] and box[2] + 0.7 > o.bbox[0] and
                       box[1] - 0.7 < o.bbox[3] and box[3] + 0.7 > o.bbox[1] for o in others):
                    continue
                dist = rect_dist((box[0] + box[2]) / 2, (box[1] + box[3]) / 2,
                                 (box[2] - box[0]) / 2, (box[3] - box[1]) / 2)
                for f in self.fields:
                    f.add("GND", box, dist)

    # -- GND stitching -------------------------------------------------------
    def stitch(self):
        """Adds GND vias where a pour region on one layer is cut off from the
        rest of the GND copper by tracks, so the pour can fill it. Returns
        (vias added, cut-off area before, cut-off area after) in mm2, summed
        over both layers; areas are estimates on the 0.32 mm field grid."""
        need_pour = 0.3 + 0.125 + 0.03          # zone clearance + half min width
        need_via = VIA[False][0] / 2 + CLEARANCE + 0.08
        total = NX * NY
        comp = [[-1] * total, [-1] * total]
        sizes = [[], []]
        for layer in (0, 1):
            f, c = self.fields[layer], comp[layer]
            for start in range(total):
                if c[start] != -1 or not f.free(start, "GND", need_pour):
                    continue
                label = len(sizes[layer])
                c[start] = label
                stack, count = [start], 0
                while stack:
                    k = stack.pop()
                    count += 1
                    i = k % NX
                    for nk, ok in ((k - 1, i > 0), (k + 1, i < NX - 1), (k - NX, k >= NX), (k + NX, k < total - NX)):
                        if ok and c[nk] == -1 and f.free(nk, "GND", need_pour):
                            c[nk] = label
                            stack.append(nk)
                sizes[layer].append(count)
        live = [[False] * len(sizes[0]), [False] * len(sizes[1])]
        # no stitching via on or right next to a pad or a mounting hole
        near_pad = bytearray(total)
        for p in self.pads:
            i1, i2 = max(0, int((p.bbox[0] - 1.5) / H)), min(NX - 1, int((p.bbox[2] + 1.5) / H) + 1)
            j1, j2 = max(0, int((p.bbox[1] - 1.5) / H)), min(NY - 1, int((p.bbox[3] + 1.5) / H) + 1)
            for j in range(j1, j2 + 1):
                for i in range(i1, i2 + 1):
                    if p.dist(i * H, j * H) < 1.0:
                        near_pad[j * NX + i] = 1

        # GND items touching each region; a region held by a single pad is
        # what KiCad calls an isolated island and needs a via as well
        contacts = [[set() for _ in sizes[0]], [set() for _ in sizes[1]]]

        def mark(layer, x, y, who):
            i, j = int(round(x / H)), int(round(y / H))
            if 0 <= i < NX and 0 <= j < NY and comp[layer][j * NX + i] >= 0:
                contacts[layer][comp[layer][j * NX + i]].add(who)

        for n, p in enumerate(self.pads):        # the pour reaches every GND pad
            if p.net == "GND" and not p.npth:
                for layer in (0, 1):
                    for dx, dy in ((0, 0), (p.hx + 0.6, 0), (-p.hx - 0.6, 0), (0, p.hy + 0.6), (0, -p.hy - 0.6)):
                        mark(layer, p.bx + dx, p.by + dy, ("pad", n))
        for layer, x, y in self.gnd_points:      # and every GND track end / via
            mark(layer, x, y, ("point", round(x, 2), round(y, 2)))
        for layer in (0, 1):
            for label, who in enumerate(contacts[layer]):
                live[layer][label] = len(who) >= 2
        weak = [[len(who) == 1 for who in contacts[0]], [len(who) == 1 for who in contacts[1]]]
        close_pad = bytearray(total)             # relaxed pad distance for the single-pad regions
        for p in self.pads:
            i1, i2 = max(0, int((p.bbox[0] - 1.0) / H)), min(NX - 1, int((p.bbox[2] + 1.0) / H) + 1)
            j1, j2 = max(0, int((p.bbox[1] - 1.0) / H)), min(NY - 1, int((p.bbox[3] + 1.0) / H) + 1)
            for j in range(j1, j2 + 1):
                for i in range(i1, i2 + 1):
                    if p.dist(i * H, j * H) < (0.35 if p.net == "GND" and not p.npth else 1.0):
                        close_pad[j * NX + i] = 1

        def dead_area():
            return sum(n for layer in (0, 1) for n, alive in zip(sizes[layer], live[layer]) if not alive) * H * H

        before = dead_area()
        added = 0
        progress = True
        while progress:
            progress = False
            for layer in (0, 1):
                other = 1 - layer
                for label, alive in enumerate(live[layer]):
                    single = weak[layer][label]
                    if alive or (not single and sizes[layer][label] * H * H < 3.0):
                        continue
                    blocked = close_pad if single else near_pad
                    best, best_room = None, 0.0
                    c = comp[layer]
                    for k in range(total):
                        if c[k] != label or blocked[k]:
                            continue
                        ok = comp[other][k]
                        if ok < 0 or not live[other][ok]:
                            continue
                        room = INF
                        for fl in self.fields:
                            room = min(room, fl.d2[k] if fl.n1[k] == "GND" else fl.d1[k])
                        if room >= need_via and room > best_room:
                            best, best_room = k, min(room, 3.0)
                            if best_room >= 3.0:
                                break
                    if best is None:
                        continue
                    self.add_via("GND", ((best % NX) * H, (best // NX) * H), False)
                    live[layer][label] = True
                    added += 1
                    progress = True
        return added, before, dead_area()

    # -- output -------------------------------------------------------------
    def point(self, x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(x + BOARD_X), pcbnew.FromMM(y + BOARD_Y))

    def add_track(self, net, layer, a, b, width):
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-6:
            return
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(self.point(*a))
        t.SetEnd(self.point(*b))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(LAYERS[layer])
        t.SetNet(self.board.FindNet(net))
        self.board.Add(t)
        self.tracks += 1
        self.length += math.hypot(a[0] - b[0], a[1] - b[1])
        box = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        self.fields[layer].add(net, box, segment_dist(a[0], a[1], b[0], b[1], width / 2))
        if net == "GND":
            self.gnd_points += [(layer, a[0], a[1]), (layer, b[0], b[1])]

    def add_via(self, net, at, power):
        diameter, drill = VIA[power]
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(self.point(*at))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        try:
            v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(diameter))
        except TypeError:
            v.SetWidth(pcbnew.FromMM(diameter))
        v.SetDrill(pcbnew.FromMM(drill))
        v.SetNet(self.board.FindNet(net))
        self.board.Add(v)
        self.vias += 1
        if net == "GND":
            self.gnd_points += [(0, at[0], at[1]), (1, at[0], at[1])]
        for layer in (0, 1):
            self.fields[layer].add(net, (at[0], at[1], at[0], at[1]), circle_dist(at[0], at[1], diameter / 2))

    # -- search -------------------------------------------------------------
    def search(self, net, width, sources, targets, power):
        need = width / 2 + CLEARANCE + 0.02
        need_diag = need + 0.08
        need_via = VIA[power][0] / 2 + CLEARANCE + 0.05
        fields = self.fields
        best = {}
        heap = []
        # state = (layer, i, j, direction); direction -1 = none yet
        for layer, i, j in sources:
            s = (layer, i, j, -1)
            best[s] = 0.0
            heap.append((0.0, s))
        heapq.heapify(heap)
        parent = {s: None for _, s in heap}
        while heap:
            cost, state = heapq.heappop(heap)
            if best.get(state, INF) < cost:
                continue
            layer, i, j, direction = state
            if (layer, i, j) in targets:
                path = []
                while state is not None:
                    path.append(state[:3])
                    state = parent[state]
                return path[::-1]
            f = fields[layer]
            factor = BACK_LAYER_FACTOR if layer == 1 else 1.0
            for index, (di, dj, step) in enumerate(MOVES):
                ni, nj = i + di, j + dj
                if not (0 <= ni < NX and 0 <= nj < NY):
                    continue
                n = need_diag if di and dj else need
                if not f.free(nj * NX + ni, net, n):
                    continue
                if not f.free((j + dj // 2) * NX + i + di // 2, net, n):
                    continue
                turn = 0.0
                if direction >= 0:
                    diff = abs(index - direction)
                    turn = TURN_COST[min(diff, 8 - diff)]
                nstate = (layer, ni, nj, index)
                ncost = cost + step * factor + turn
                if ncost < best.get(nstate, INF):
                    best[nstate] = ncost
                    parent[nstate] = state
                    heapq.heappush(heap, (ncost, nstate))
            k = j * NX + i
            other = 1 - layer
            if all(fl.d1[k] >= need_via or (fl.n1[k] == net and fl.d2[k] >= need_via and fl.d1[k] > 0.3)
                   for fl in fields) and fields[other].free(k, net, need):
                nstate = (other, i, j, -1)
                ncost = cost + VIA_COST
                if ncost < best.get(nstate, INF):
                    best[nstate] = ncost
                    parent[nstate] = state
                    heapq.heappush(heap, (ncost, nstate))
        return None

    def route_net(self, net, width):
        power = net in POWER
        pads = [p for p in self.pads if p.net == net and not p.npth]
        if len(pads) < 2:
            return
        pad_nodes = {id(p): p.nodes() for p in pads}   # by object: twin pads share a name
        cx = sum(p.x for p in pads) / len(pads)
        cy = sum(p.y for p in pads) / len(pads)
        pads.sort(key=lambda p: math.hypot(p.x - cx, p.y - cy))
        connected = [pads[0]]
        waiting = pads[1:]
        tree = {(layer, i, j) for layer in (0, 1) for i, j in pad_nodes[id(pads[0])]}
        while waiting:
            targets = {}
            for p in waiting:
                for i, j in pad_nodes[id(p)]:
                    targets[(0, i, j)] = p
                    targets[(1, i, j)] = p
            path = self.search(net, width, tree, targets, power)
            if path is None:
                self.failed.append((net, [p.name for p in waiting]))
                print(f"  FAILED {net}: cannot reach {[p.name for p in waiting]}")
                return
            hit = targets[path[-1]]
            self.emit(net, width, path, power, connected, hit)
            waiting.remove(hit)
            connected.append(hit)
            tree.update(path)
            tree.update((layer, i, j) for layer in (0, 1) for i, j in pad_nodes[id(hit)])

    def emit(self, net, width, path, power, connected, hit):
        xy = lambda s: (s[1] * H, s[2] * H)
        # stub from the first node to the centre of the pad it lies in
        first = xy(path[0])
        for p in connected:
            if p.dist(*first) <= 0 and (abs(p.x - first[0]) > 1e-6 or abs(p.y - first[1]) > 1e-6):
                self.add_track(net, path[0][0], (p.x, p.y), first, min(width, 2 * min(p.hx, p.hy)))
                break
        last = xy(path[-1])
        if abs(hit.x - last[0]) > 1e-6 or abs(hit.y - last[1]) > 1e-6:
            self.add_track(net, path[-1][0], last, (hit.x, hit.y), min(width, 2 * min(hit.hx, hit.hy)))
        start = 0
        for n in range(1, len(path)):
            a, b = path[n - 1], path[n]
            if a[0] != b[0]:                       # layer change
                if n - 1 > start:
                    self.add_track(net, a[0], xy(path[start]), xy(a), width)
                self.add_via(net, xy(a), power)
                start = n
                continue
            if n + 1 < len(path):
                c = path[n + 1]
                if c[0] == b[0] and (b[1] - a[1], b[2] - a[2]) == (c[1] - b[1], c[2] - b[2]):
                    continue
            self.add_track(net, b[0], xy(path[start]), xy(b), width)
            start = n


def add_keepout(board):
    zone = pcbnew.ZONE(board)
    zone.SetZoneName("ANTENNA_KEEPOUT")
    zone.SetIsRuleArea(True)
    zone.SetLayerSet(pcbnew.LSET.AllCuMask())
    for name, value in (("SetDoNotAllowZoneFills", True), ("SetDoNotAllowCopperPour", True),
                        ("SetDoNotAllowTracks", True), ("SetDoNotAllowVias", True),
                        ("SetDoNotAllowPads", False), ("SetDoNotAllowFootprints", False)):
        if hasattr(zone, name):
            getattr(zone, name)(value)
    x1, y1, x2, y2 = KEEPOUT
    outline = zone.Outline()
    outline.NewOutline()
    # the keep-out reaches past the board edge so no sliver of copper is left
    for x, y in ((x1, y1 - 1.0), (x2, y1 - 1.0), (x2, y2), (x1, y2)):
        outline.Append(pcbnew.FromMM(x + BOARD_X), pcbnew.FromMM(y + BOARD_Y))
    board.Add(zone)


def main():
    """Routes; nets that failed are routed first in the next attempt."""
    path = sys.argv[1]
    priority = []
    for attempt in range(8):
        print(f"--- attempt {attempt + 1}, priority {priority}")
        board, router = route_once(path, priority)
        if not router.failed:
            pcbnew.SaveBoard(path, board)
            print("saved")
            return 0
        for net, _ in router.failed:
            if net in priority:
                priority.remove(net)
            priority.insert(0, net)
    print("NOT SAVED: nets still failing")
    return 1


def strip_tracks(text):
    """Board file text without its top-level (segment ...), (arc ...), (via ...)
    blocks. Done on the text because removing hundreds of tracks through the
    pcbnew API leaves the Python wrapper objects unusable."""
    out, i, depth, in_string = [], 0, 0, False
    n = len(text)
    while i < n:
        c = text[i]
        if in_string:
            if c == "\\":
                out.append(text[i:i + 2])
                i += 2
                continue
            if c == '"':
                in_string = False
        elif c == '"':
            in_string = True
        elif c == "(":
            if depth == 1 and text.startswith(("(segment", "(via", "(arc"), i) \
                    and text[i + 1:i + 9].split()[0] in ("segment", "via", "arc"):
                d, j, s = 0, i, False
                while True:
                    ch = text[j]
                    if s:
                        if ch == "\\":
                            j += 1
                        elif ch == '"':
                            s = False
                    elif ch == '"':
                        s = True
                    elif ch == "(":
                        d += 1
                    elif ch == ")":
                        d -= 1
                        if d == 0:
                            break
                    j += 1
                i = j + 1
                while out and out[-1] in " \t":
                    out.pop()
                if out and out[-1] == "\n":
                    out.pop()
                continue
            depth += 1
        elif c == ")":
            depth -= 1
        out.append(c)
        i += 1
    return "".join(out)


def route_once(path, priority):
    with open(path, encoding="utf-8") as handle:
        original = handle.read()
    stripped = strip_tracks(original)
    if stripped != original:
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(stripped)
    board = pcbnew.LoadBoard(path)
    assert len(board.GetTracks()) == 0, "tracks were not stripped"
    # zones read back from a file cannot be inspected through this API, so the
    # keep-out is only added when the file does not contain it yet
    with open(path, encoding="utf-8") as handle:
        if "ANTENNA_KEEPOUT" not in handle.read():
            add_keepout(board)
    router = Router(board)

    nets = {}
    for p in router.pads:
        if p.net and not p.npth:      # unused ESP32 pins exist twice (two right rows)
            nets.setdefault(p.net, []).append(p)
    nets = {n: ps for n, ps in nets.items() if len(ps) > 1}

    def span(n):
        xs, ys = [p.x for p in nets[n]], [p.y for p in nets[n]]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    power = [n for n in ("+12V_IN", "+12V_F", "+12V", "+5V", "+5V_ESP") if n in nets]
    medium = [n for n in ("+3V3", "VOC_VCC") if n in nets]
    signals = sorted((n for n in nets if n not in POWER and n not in MEDIUM), key=span)
    order = [(n, WIDTH_POWER) for n in power] + [(n, WIDTH_SIGNAL) for n in signals if span(n) < 12] \
        + [(n, WIDTH_MEDIUM) for n in medium] + [(n, WIDTH_SIGNAL) for n in signals if span(n) >= 12]
    if "GND" in nets and "--no-gnd" not in sys.argv:
        order.append(("GND", WIDTH_MEDIUM))
    widths = dict(order)
    order = [(n, widths[n]) for n in priority] + [o for o in order if o[0] not in priority]
    for net, width in order:
        before = router.tracks
        router.route_net(net, width)
        print(f"{net:14s} width {width}  pads {len(nets[net]):2d}  segments {router.tracks - before}")
    if not router.failed:
        added, before, after = router.stitch()
        print(f"stitching: {added} GND vias added, cut-off pour area {before:.0f} -> {after:.0f} mm2 (grid estimate)")
    print(f"tracks {router.tracks}, vias {router.vias}, length {router.length:.0f} mm, "
          f"failed nets {len(router.failed)}")
    return board, router


if __name__ == "__main__":
    sys.exit(main())
