"""Files that also go into the minimal candidate image: the typed wire codec and the invocation bridge.

Both are standard library only (the bridge uses NumPy when the candidate imported it) and import nothing
from gymhub, so the image holds these two files, Python and pinned NumPy, and nothing else.
"""
