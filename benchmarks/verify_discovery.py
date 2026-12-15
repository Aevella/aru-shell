from discovery import Discovery, order

schedules = [tuple(order(i, j)) for i in range(2) for j in range(3)]
assert len(set(schedules)) == 6
native = [{"type":"function","function":{"name":name,"description":"example"}} for name in "abc"]
d = Discovery(native)
first = d.tools()
assert d.load({"names": ["c", "a"]}) == {"available": ["a","c"]}
assert len(first) == 1 and d.tools()[1:] == [native[0], native[2]]
try:
    d.load({"names": ["b","missing"]})
except ValueError:
    pass
else:
    raise AssertionError("accepted unknown tools")
assert d.loaded == {"a", "c"} and not Discovery(native).loaded
