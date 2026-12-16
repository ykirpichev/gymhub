"""Memory Systems. One private cache, byte addresses, 32-bit unsigned data."""
MASK = (1 << 32) - 1


def address(a):
    if not 0 <= a < 1024 or a % 4:
        raise ValueError(f"illegal word address {a}")


class Ram:
    def __init__(self, data=()):
        self.bytes = bytearray(1024)
        for i, value in enumerate(data):
            self.write(4*i, value)

    def read(self, a):
        address(a)
        # BEGIN 1 Read four little-endian bytes as one unsigned integer.
        return int.from_bytes(self.bytes[a:a+4], "little")
        # END

    def write(self, a, value):
        address(a)
        # BEGIN 1 Mask value to 32 bits, then replace exactly four bytes.
        self.bytes[a:a+4] = (value & MASK).to_bytes(4, "little")
        # END


def split(a, sets):
    address(a)
    # BEGIN 2 Return the tuple (tag, set number, word slot).
    block, offset = divmod(a,16)
    tag, index = divmod(block,sets)
    return tag, index, offset//4
    # END


def join(tag, index, sets, slot=0):
    # BEGIN 2 Return a byte address using the stored tag.
    return 16*(tag*sets+index)+4*slot
    # END


class Cache:
    def __init__(self, ram, lines=4, ways=1, policy="LRU"):
        if lines < 1 or ways < 1 or lines % ways or policy not in ("LRU","FIFO"):
            raise ValueError("invalid geometry or policy")
        self.ram, self.policy = ram, policy
        self.sets = lines//ways
        self.rows = [[None]*ways for _ in range(self.sets)]
        self.order = [[] for _ in self.rows]  # oldest way first
        self.bus = []  # accepted transfers only, (write, byte address, value)
        self.hits = self.misses = 0

    def find(self, index, tag):
        # BEGIN 3 Return matching way number, or None. An empty way cannot hit.
        for w, line in enumerate(self.rows[index]):
            if line is not None and line["tag"] == tag:
                return w
        return None
        # END

    def fill(self, index, tag):
        # BEGIN 3 Read four words, log each (0, address, value) and return a clean line dict.
        words = []
        for j in range(4):
            a = join(tag,index,self.sets,j)
            value = self.ram.read(a)
            self.bus.append((0,a,value))
            words.append(value)
        return {"tag":tag, "words":words, "dirty":False}
        # END

    def victim(self, index):
        # BEGIN 4 Use the lowest empty way first, then the oldest way in order[index].
        row = self.rows[index]
        return row.index(None) if None in row else self.order[index][0]
        # END

    def touch(self, index, way, hit):
        # BEGIN 4 Append on fill, refresh on LRU hits. Keep way numbers unique.
        order = self.order[index]
        if hit and self.policy == "FIFO":
            return
        if way in order:
            order.remove(way)
        order.append(way)
        # END

    def drain(self, index, line):
        # BEGIN 5 Send four writes for a dirty victim, logging (1, address, value). Clear dirty.
        if line and line["dirty"]:
            for j,value in enumerate(line["words"]):
                a = join(line["tag"],index,self.sets,j)
                self.ram.write(a,value)
                self.bus.append((1,a,value))
            line["dirty"] = False
        # END

    def store(self, line, slot, value):
        # BEGIN 5 Update only one word, mask it and mark the line dirty.
        line["words"][slot] = value & MASK
        line["dirty"] = True
        # END

    def access(self, a, value=None):
        tag,index,slot = split(a,self.sets)
        row = self.rows[index]
        way = self.find(index,tag)
        hit = way is not None
        if hit:
            self.hits += 1
        else:
            self.misses += 1
            way = self.victim(index) if len(row)>1 else 0
            if row[way] and row[way]["dirty"]:
                self.drain(index,row[way])
            row[way] = self.fill(index,tag)
        if len(row)>1:
            self.touch(index,way,hit)
        if value is not None:
            self.store(row[way],slot,value)
        return row[way]["words"][slot]

    def timed(self, a, value=None, gap=0):
        before = len(self.bus)
        result = self.access(a,value)
        beats = self.bus[before:]
        # BEGIN 6 Return (result, edges). Emit LOOKUP, gap WAITs per beat, beat tuples, REPLAY on miss.
        edges = ["LOOKUP"]
        for beat in beats:
            edges += ["WAIT"]*gap + [beat]
        if beats:
            edges.append("REPLAY")
        return result, edges
        # END


def adversary():
    # BEGIN 9 Return a list of (address, value or None) that catches a dirty bit cleared on read.
    return [(84,99),(80,None),(16,None),(84,None)]
    # END


def choose(results):
    # BEGIN 10 Return the name with least elapsed time, breaking ties by bus bytes then name.
    return min(results, key=lambda name: (results[name][0]*results[name][1], results[name][2], name))
    # END
