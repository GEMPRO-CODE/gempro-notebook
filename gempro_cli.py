"""Offline template picker for the GEMPRO notebook (Python standard library only)."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

REPOSITORY = "GEMPRO-CODE/gempro-notebook"
BEGIN = "// begin template //"
END = "// end template //"
INDEX = "index.json"


class CliError(Exception):
    pass


def safe_path(name):
    path = PurePosixPath(name)
    if (not name or path.is_absolute() or ".." in path.parts or "\\" in name
            or any(ord(c) < 32 for c in name)):
        raise CliError(f"Invalid template path: {name!r}")
    return path


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def arguments(text, start, count):
    """Read the braced arguments used by the notebook entry macros."""
    result = []
    for _ in range(count):
        while start < len(text) and text[start].isspace():
            start += 1
        if start == len(text) or text[start] != "{":
            raise CliError("Malformed notebook entry: expected a braced argument")
        start += 1
        begin, depth = start, 1
        while start < len(text) and depth:
            if text[start] == "\\" and start + 1 < len(text):
                start += 2
                continue
            if text[start] == "{":
                depth += 1
            elif text[start] == "}":
                depth -= 1
            start += 1
        if depth:
            raise CliError("Malformed notebook entry: unclosed argument")
        result.append(text[begin:start - 1])
    return result


def plain_title(title):
    title = re.sub(r"\\[a-zA-Z]+\*?", "", title)
    return " ".join(title.replace("{", "").replace("}", "").split())


def extract(source, name):
    if BEGIN not in source and END not in source:
        return source.rstrip() + "\n"
    if source.count(BEGIN) != 1 or source.count(END) != 1:
        raise CliError(f"Expected one pair of template markers in {name}")
    begin, end = source.index(BEGIN) + len(BEGIN), source.index(END)
    if end < begin:
        raise CliError(f"Reversed template markers in {name}")
    return source[begin:end].strip("\r\n") + "\n"


def edition_text(text, extended):
    """Select the notebook's nested ifextended/else branches without running TeX."""
    text = re.sub(r"(?<!\\)%[^\n]*", "", text)
    active = [True]
    result = []
    for i, part in enumerate(re.split(r"\\(ifextended|else|fi)\b", text)):
        if i % 2 == 0:
            if active[-1]:
                result.append(part)
        elif part == "ifextended":
            active.append(active[-1] and extended)
        elif len(active) == 1:
            raise CliError(f"Unexpected notebook directive: {part}")
        elif part == "else":
            active[-1] = active[-2] and not active[-1]
        elif part == "fi":
            active.pop()
    if len(active) != 1:
        raise CliError("Unclosed notebook conditional")
    return "".join(result)


def edition_catalog(files, extended):
    entries = {}
    sizes = {"templateentry": 4, "mintedentry": 5, "addtemplate": 1}
    if "content/book.tex" in files:
        book = edition_text(files["content/book.tex"], extended)
        topics = re.findall(r"\\input\{(content/[^/]+/main)(?:\.tex)?\}", book)
        filenames = [topic + ".tex" for topic in topics]
    else:
        filenames = [name for name in files if re.fullmatch(r"content/[^/]+/main\.tex", name)]
    for filename in filenames:
        if filename not in files:
            raise CliError(f"Missing notebook topic: {filename}")
        text = edition_text(files[filename], extended)
        for match in re.finditer(r"\\(templateentry|mintedentry|addtemplate)\b", text):
            macro = match.group(1)
            args = arguments(text, match.end(), sizes[macro])
            source = args[-1]
            if not source.startswith("content/"):
                source = "content/" + source
            safe_path(source)
            if source not in files:
                raise CliError(f"Missing source referenced by {filename}: {source}")
            name = source.removeprefix("content/")
            title = plain_title(args[0]) if macro != "addtemplate" else ""
            title = title or PurePosixPath(name).stem.replace("-", " ")
            code = extract(files[source], source)
            entries[name] = {"id": name, "title": title, "sha256": digest(code), "code": code}
    return entries


def catalog(files):
    entries = {}
    for edition in ("compact", "extended"):
        for name, entry in edition_catalog(files, edition == "extended").items():
            entries.setdefault(name, entry).setdefault("editions", []).append(edition)
    if not entries:
        raise CliError("No notebook templates found in source")
    return [entries[key] for key in sorted(entries)]


def local_source(root):
    root = root.expanduser().resolve()
    content = root / "content"
    if not content.is_dir():
        raise CliError(f"Not a notebook checkout (missing content/): {root}")
    files = {}
    for path in content.rglob("*"):
        if path.is_file():
            if not path.resolve().is_relative_to(content.resolve()):
                raise CliError(f"Source link leaves content/: {path}")
            if path.suffix in {".tex", ".cpp", ".py"} or path.name in {".bashrc", ".vimrc"}:
                files[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8")
    return files, str(root)


def archive_source(data):
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            parts = PurePosixPath(member.name).parts
            if len(parts) < 3 or parts[1] != "content":
                continue
            name = "/".join(parts[1:])
            safe_path(name)
            path = PurePosixPath(name)
            if path.suffix not in {".tex", ".cpp", ".py"} and path.name not in {".bashrc", ".vimrc"}:
                continue
            if not member.isfile() or member.size > 2_000_000:
                raise CliError(f"Invalid archive member: {member.name}")
            with archive.extractfile(member) as stream:
                files[name] = stream.read().decode("utf-8")
    return files


def remote_source(ref):
    url = f"https://codeload.github.com/{REPOSITORY}/tar.gz/{urllib.parse.quote(ref, safe='')}"
    request = urllib.request.Request(url, headers={"User-Agent": "gempro-notebook-cli"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(32_000_001)
    if len(data) > 32_000_000:
        raise CliError("Repository archive exceeds 32 MB")
    return archive_source(data), f"https://github.com/{REPOSITORY}/tree/{ref}"


def load_index(root, required=True):
    path = root / INDEX
    if not path.exists():
        if required:
            raise CliError("No templates synced. Run 'gempro-notebook sync' first.")
        return {"templates": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["version"] not in (1, 2) or not isinstance(data["templates"], list):
            raise ValueError("unsupported index format")
        if required and data["version"] == 1:
            raise CliError("Run 'gempro-notebook sync' once to index notebook editions.")
        seen = set()
        for entry in data["templates"]:
            name = entry["id"]
            safe_path(name)
            if name in seen or len(PurePosixPath(name).parts) < 2:
                raise ValueError("duplicate or invalid template id")
            seen.add(name)
            if data["version"] == 2 and entry["editions"] not in (
                    ["compact"], ["extended"], ["compact", "extended"]):
                raise ValueError("invalid notebook editions")
            if not isinstance(entry["title"], str) or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
                raise ValueError("invalid template metadata")
        return data
    except (KeyError, TypeError, ValueError) as error:
        raise CliError(f"Invalid template index {path}: {error}") from error


def target_path(root, name):
    path = root.joinpath(*safe_path(name).parts)
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise CliError(f"Template path escapes cache or is a symlink: {name}")
    return path


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(text)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def sync(root, source, ref, force=False):
    files, origin = local_source(source) if source else remote_source(ref)
    entries = catalog(files)
    old = {entry["id"]: entry for entry in load_index(root, required=False)["templates"]}
    new = {entry["id"]: entry for entry in entries}
    # Check every collision before modifying any cache file. Preserve custom files.
    for name in old.keys() | new.keys():
        path = target_path(root, name)
        if path.exists():
            if not path.is_file():
                raise CliError(f"Expected a template file: {path}")
            current = digest(path.read_text(encoding="utf-8"))
            expected = old.get(name, {}).get("sha256")
            incoming = new.get(name, {}).get("sha256")
            if current not in {expected, incoming} and not force:
                raise CliError(f"Local changes in {path}; save them elsewhere or sync with --force.")
    for entry in entries:
        atomic_write(target_path(root, entry["id"]), entry["code"])
    metadata = [{key: value for key, value in entry.items() if key != "code"} for entry in entries]
    atomic_write(root / INDEX, json.dumps({"version": 2, "source": origin, "templates": metadata},
                                         ensure_ascii=False, indent=2) + "\n")
    for name in old.keys() - new.keys():
        target_path(root, name).unlink(missing_ok=True)
    print(f"Synced {len(entries)} templates to {root}")


def templates(root, extended):
    edition = "extended" if extended else "compact"
    return [e for e in load_index(root)["templates"] if edition in e["editions"]]


def lookup(root, name, extended=False):
    entries = templates(root, extended)
    exact = [entry for entry in entries if entry["id"] == name]
    matches = exact or [entry for entry in entries if PurePosixPath(entry["id"]).stem == name]
    if not matches:
        hint = " Try -e for the extended edition." if not extended else ""
        raise CliError(f"Unknown template: {name}.{hint}")
    if len(matches) != 1:
        raise CliError(f"Ambiguous template {name}: " + ", ".join(entry["id"] for entry in matches))
    return matches[0]


def read_template(root, name, extended=False):
    entry = lookup(root, name, extended)
    path = target_path(root, entry["id"])
    if not path.is_file():
        raise CliError(f"Missing cached template {entry['id']}; run 'gempro-notebook sync'.")
    return entry, path.read_text(encoding="utf-8")


def clipboard(text):
    candidates = []
    if sys.platform == "darwin":
        candidates.append(["pbcopy"])
    if os.environ.get("WAYLAND_DISPLAY"):
        candidates.append(["wl-copy"])
    if os.environ.get("DISPLAY"):
        candidates += [["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    if sys.platform == "win32" or os.environ.get("WSL_DISTRO_NAME"):
        candidates.append(["clip.exe"])
    failures = []
    for command in candidates:
        if not shutil.which(command[0]):
            continue
        data = text.encode("utf-16le" if command[0] == "clip.exe" else "utf-8")
        try:
            # Clipboard owners can fork and retain stdout/stderr after the parent
            # exits. Pipes would make communicate() wait for the daemon's EOF.
            result = subprocess.run(command, input=data, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as error:
            failures.append(str(error))
            continue
        if result.returncode == 0:
            return
        failures.append(f"{command[0]} exited {result.returncode}")
    detail = " (" + "; ".join(failures) + ")" if failures else ""
    raise CliError("Clipboard unavailable" + detail + ". Install wl-clipboard (Wayland), xclip/xsel "
                   "(X11), or use pbcopy (macOS)/clip.exe (Windows/WSL). "
                   "Without a desktop clipboard, use 'gempro-notebook show ID' or 'gempro-notebook pick --stdout'.")


def copy_template(root, name, extended=False):
    entry, code = read_template(root, name, extended)
    clipboard(code)
    print(f"Copied {entry['id']}", file=sys.stderr)


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(c))


def fuzzy_matches(query, text):
    for token in fold(query).split():
        chars = iter(fold(text))
        if not all(any(c == needle for c in chars) for needle in token):
            return False
    return True


def pick(root, query, stdout=False, extended=False):
    entries = templates(root, extended)
    if not shutil.which("fzf"):
        raise CliError("Install fzf to use the picker. 'gempro-notebook list', 'show', and 'copy' work without it.")
    command = shlex.join([sys.executable, str(Path(__file__).resolve()),
                          "--templates-dir", str(root), "show"] + (["-e"] if extended else [])) + " {1}"
    env = os.environ.copy()
    # User defaults can enable multi-select or replace bindings expected by this CLI.
    env.pop("FZF_DEFAULT_OPTS", None)
    env.pop("FZF_DEFAULT_OPTS_FILE", None)
    result = subprocess.run(
        ["fzf", "--no-multi", "--delimiter=\t", "--query", query,
         "--prompt=gempro-notebook> ", "--header=Enter: copy template | Esc: cancel" if not stdout
         else "--header=Enter: print template | Esc: cancel",
         "--preview", command, "--preview-window=right:60%:wrap"],
        input="".join(f"{entry['id']}\t{entry['title']}\n" for entry in entries),
        text=True, encoding="utf-8", stdout=subprocess.PIPE, env=env)
    if result.returncode in {1, 130}:
        return
    if result.returncode:
        raise CliError(f"fzf failed (exit {result.returncode})")
    name = result.stdout.rstrip("\n").split("\t")[0]
    if stdout:
        sys.stdout.write(read_template(root, name, extended)[1])
    else:
        copy_template(root, name, extended)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gempro-notebook", description=__doc__)
    parser.add_argument("--templates-dir", type=Path,
                        default=Path.home() / ".gempro" / "templates",
                        help="cache directory (default: ~/.gempro/templates)")
    commands = parser.add_subparsers(dest="command")
    sync_parser = commands.add_parser("sync", help="sync all notebook entries from GitHub or a checkout")
    sync_parser.add_argument("--source", type=Path, help="local repository root (avoids network)")
    sync_parser.add_argument("--ref", default="main", help="GitHub branch, tag, or commit (default: main)")
    sync_parser.add_argument("--force", action="store_true", help="replace locally edited managed templates")
    pick_parser = commands.add_parser("pick", help="fuzzy-find with preview; Enter copies")
    pick_parser.add_argument("query", nargs="*", help="initial fuzzy query")
    pick_parser.add_argument("--stdout", action="store_true", help="print selected code instead of copying")
    list_parser = commands.add_parser("list", help="list template IDs and titles, optionally fuzzy-filtered")
    list_parser.add_argument("query", nargs="*")
    lookups = []
    for command in ("show", "copy"):
        sub = commands.add_parser(command, help=f"{command} an exact template ID or unique basename")
        sub.add_argument("id")
        lookups.append(sub)
    for command in (parser, pick_parser, list_parser, *lookups):
        command.add_argument("-e", "--extended", action="store_true",
                             default=False if command is parser else argparse.SUPPRESS,
                             help="use the extended notebook (default: compact)")
    args = parser.parse_args(argv)
    root = args.templates_dir.expanduser().resolve()
    try:
        if args.command == "sync":
            sync(root, args.source, args.ref, args.force)
        elif args.command == "list":
            for entry in templates(root, args.extended):
                if fuzzy_matches(" ".join(args.query), entry["id"] + " " + entry["title"]):
                    print(f"{entry['id']}\t{entry['title']}")
        elif args.command == "show":
            sys.stdout.write(read_template(root, args.id, args.extended)[1])
        elif args.command == "copy":
            copy_template(root, args.id, args.extended)
        else:
            pick(root, " ".join(getattr(args, "query", [])), getattr(args, "stdout", False), args.extended)
        return 0
    except BrokenPipeError:
        return 0
    except (CliError, OSError, UnicodeError, tarfile.TarError, urllib.error.URLError) as error:
        print(f"gempro-notebook: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
