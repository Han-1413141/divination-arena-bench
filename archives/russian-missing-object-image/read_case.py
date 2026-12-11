"""仅从本目录的冻结清单出卷或查询。"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from reference_cards import forum_archive


def packet(case):
    return forum_archive.packet(HERE, case)


lookup = forum_archive.lookup

if __name__ == "__main__":
    forum_archive.main(HERE)
