#!/usr/bin/env python3
# OLIB-FORK FILE: not part of upstream Frappe CRM. Checks that all fork changes are marked and documented.
"""Compare the fork with the upstream release it is based on and report unmarked changes.

    python3 scripts/check_fork_markers.py              # base = newest upstream tag (v16.*) in our history
    python3 scripts/check_fork_markers.py --base v16.5.1

Rules: see OLIB_CHANGES.md. New files must be known to git (`git add`) to be checked.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = "OLIB_CHANGES.md"
# a marker counts only at the start of a comment, not when documentation mentions it
MARKER = re.compile(r"(?:#|//|<!--)\s*OLIB-FORK( BEGIN| END|:)")
COMMENT = re.compile(r"^\s*(#|//|<!--|/\*|\*|was:)")


def git(*args):
	return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def marked_lines(path, lines, errors):
	"""Line numbers covered by BEGIN/END blocks or by a single-line marker (it covers the next code line)."""
	marked, begin, single = set(), None, False
	for no, line in enumerate(lines, 1):
		match = MARKER.search(line)
		marker = match[1].strip() if match else None
		if marker == "BEGIN":
			if begin:
				errors.append(f"{path}:{no}: BEGIN inside the block from line {begin}")
			begin = no
		elif marker == "END":
			if not begin:
				errors.append(f"{path}:{no}: END without BEGIN")
			begin = None
			marked.add(no)
		elif marker == ":":
			single = True
		if begin or single:
			marked.add(no)
		if single and line.strip() and not COMMENT.match(line):
			single = False
	if begin:
		errors.append(f"{path}:{begin}: BEGIN without END")
	return marked


def check_changed_file(base, path, errors):
	lines = (ROOT / path).read_text().splitlines()
	marked = marked_lines(path, lines, errors)
	for hunk in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", git("diff", "-U0", base, "--", path), re.M):
		start, count = int(hunk[1]), int(hunk[2] or 1)
		# a pure deletion has no new lines: the line before or after it must be marked
		if count == 0:
			if not {start, start + 1} & marked:
				errors.append(f"{path}:{start}: deleted upstream code without marker")
			continue
		for no in range(start, start + count):
			if no not in marked and lines[no - 1].strip():
				errors.append(f"{path}:{no}: change without marker: {lines[no - 1].strip()[:70]}")
				break


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("--base", help="upstream tag or commit to compare with")
	base = parser.parse_args().base or git("describe", "--tags", "--match", "v16.*", "--abbrev=0").strip()

	errors = []
	documented = (ROOT / DOC).read_text()
	changes = [line.split("\t") for line in git("diff", "--name-status", "--no-renames", base).splitlines()]
	for status, path in changes:
		if status == "M":
			check_changed_file(base, path, errors)
		elif status == "A" and "OLIB-FORK FILE" not in "\n".join((ROOT / path).read_text().splitlines()[:5]):
			errors.append(f"{path}: file exists only in the fork but has no OLIB-FORK FILE header")
		if f"`{path}`" not in documented:
			errors.append(f"{path}: not listed in {DOC}")

	print("\n".join(errors) or f"OK: {len(changes)} files differ from {base}, all marked and documented")
	return bool(errors)


if __name__ == "__main__":
	sys.exit(main())
