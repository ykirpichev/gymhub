import sys; sys.path.insert(0, ".")
from pathlib import Path
from gymkit import rattle; rattle.print = lambda *a, **k: None
import deploy.rattle.check_course as c
c.COURSE = Path("exp/course.gym.md")
if c.COURSE.exists():
    print("=====EXP pairs"); r = c.main(); print("=====END")
