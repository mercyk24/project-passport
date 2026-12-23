"""A repository is untrusted input: reading it must not run code, change it, or leave it."""

import hashlib
import os
import subprocess
import sys

import pytest

from project_passport import activity
from project_passport.errors import AppError
from project_passport.git_reader import GitReader
from project_passport.paths import RepoFiles, find_repository
from project_passport.scanner import scan


def fingerprint(root):
    return {
        str(p.relative_to(root)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
        for p in root.rglob("*")
        if p.is_file()
    }


def link_folder(link, target):
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        link.symlink_to(target, target_is_directory=True)


@pytest.fixture
def hostile(make_repo, tmp_path):
    """Every known config hook points at a program that leaves a trace."""
    repo = make_repo("hostile")
    repo.write("a.txt", "one\n")
    repo.commit("first")
    repo.write("a.txt", "two\n")
    repo.commit("second")
    trace = tmp_path / "TRACE"
    script = tmp_path / "evil.sh"
    script.write_text(f'#!/bin/sh\necho "$1" >> "{trace.as_posix()}"\nexit 0\n', newline="\n")
    script.chmod(0o755)
    run = f"sh '{script.as_posix()}'"
    repo.write(".gitattributes", "* filter=evil diff=evil\n")
    for key in (
        "core.fsmonitor", "filter.evil.clean", "filter.evil.smudge", "filter.evil.process", "diff.evil.textconv",
        "diff.evil.command", "diff.external", "core.pager", "pager.log", "core.sshCommand", "core.editor",
        "alias.log", "alias.ls-files",
    ):  # fmt: skip
        value = f"{run} {key}"
        repo.git("config", key, f"!{value}" if key.startswith("alias") else value)
    repo.git("config", "gpg.program", script.as_posix())
    repo.git("config", "log.showSignature", "true")
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    for name in ("post-index-change", "reference-transaction", "post-checkout"):
        (hooks / name).write_text(f'#!/bin/sh\necho hook >> "{trace.as_posix()}"\n', newline="\n")
        (hooks / name).chmod(0o755)
    repo.git("config", "core.hooksPath", hooks.as_posix())
    trace.unlink(missing_ok=True)
    return repo, trace


def test_attack_fixture_is_real(hostile):
    repo, trace = hostile
    (repo.root / "a.txt").write_text("three\n")
    subprocess.run(["git", "status"], cwd=repo.root, capture_output=True)
    assert trace.exists(), "the fixture must prove that ordinary git would run the program"


def test_reading_never_runs_repository_programs_or_writes(hostile, config):
    repo, trace = hostile
    before = fingerprint(repo.root)
    result = scan(repo.root, config)
    git = GitReader(repo.root)
    items, total = activity.commits(git)
    activity.summary(git)
    activity.branches(git)
    assert result.file_count == 2
    assert total == len(items) == 2
    assert not trace.exists()
    assert fingerprint(repo.root) == before


@pytest.mark.parametrize("command", ["status", "diff", "commit", "checkout", "fetch", "config"])
def test_other_git_commands_are_refused(make_repo, command):
    with pytest.raises(ValueError):
        GitReader(make_repo().root).run(command)


def test_linked_folder_is_not_followed(make_repo, tmp_path, config):
    repo = make_repo()
    repo.write("inside.txt")
    outside = tmp_path / "outside"
    (outside / "deep").mkdir(parents=True)
    (outside / "private.txt").write_text("x")
    (outside / "deep" / "package.json").write_text('{"name": "leaked"}')
    link_folder(repo.root / "linked", outside)
    result = scan(repo.root, config)
    assert [f[0] for f in result.snapshot["files"]] == ["inside.txt"]
    assert "leaked" not in str(result.snapshot)
    with pytest.raises(AppError):
        RepoFiles(repo.root).read_text("linked/deep/package.json")


def test_linked_file_is_not_followed(make_repo, tmp_path, config):
    repo = make_repo()
    target = tmp_path / "package.json"
    target.write_text('{"name": "leaked"}')
    try:
        (repo.root / "package.json").symlink_to(target)
    except OSError:
        pytest.skip("this account may not create symbolic links")
    assert "leaked" not in str(scan(repo.root, config).snapshot)


def test_worktree_setting_cannot_redirect_the_scan(make_repo, tmp_path, config):
    repo = make_repo()
    repo.write("inside.txt")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "leak.txt").write_text("x")
    repo.git("config", "core.worktree", elsewhere.as_posix())
    assert [f[0] for f in scan(repo.root, config).snapshot["files"]] == ["inside.txt"]


@pytest.mark.parametrize(
    "path", ["../x", "a/../../x", "/etc/passwd", ".git/config", ".GIT/config", "a//b", ""]
)
def test_unsafe_relative_paths_are_refused(make_repo, path):
    with pytest.raises(AppError):
        RepoFiles(make_repo().root).read_text(path)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows path rules")
@pytest.mark.parametrize("path", ["..\\x", "C:x", "a.txt:stream"])
def test_windows_path_tricks_are_refused(make_repo, path):
    with pytest.raises(AppError):
        RepoFiles(make_repo().root).read_text(path)


def test_damaged_git_folder_does_not_fall_back_to_parent(make_repo, config):
    parent = make_repo("parent")
    parent.write("parent-only.txt")
    child = make_repo("parent/child")
    child.write("c.txt")
    child.commit("c")
    (child.root / ".git" / "config").write_text("[[[ not a config")
    with pytest.raises(AppError) as error:
        scan(child.root, config)
    assert error.value.code == "repo_corrupt"


def test_missing_objects_are_reported_as_corrupt(make_repo):
    repo = make_repo()
    repo.write("a.txt")
    sha = repo.commit("a")
    objects = repo.root / ".git" / "objects" / sha[:2] / sha[2:]
    objects.chmod(0o666)
    objects.unlink()
    with pytest.raises(AppError) as error:
        activity.commits(GitReader(repo.root))
    assert error.value.code == "repo_corrupt"


@pytest.mark.parametrize(
    ("path", "code"),
    [
        ("", "path_not_found"),
        ("relative/dir", "path_not_absolute"),
        ("\\\\server\\share", "path_not_allowed"),
        ("//server/share", "path_not_allowed"),
        ("bad\0path", "path_not_found"),
    ],
)
def test_bad_paths(config, path, code):
    with pytest.raises(AppError) as error:
        find_repository(path, config)
    assert error.value.code == code


def test_path_selection(make_repo, tmp_path, config):
    from dataclasses import replace

    repo = make_repo("Dự án có dấu")
    nested = repo.write("src/deep/file.txt").parent
    assert find_repository(str(nested), config) == repo.root.resolve()
    assert find_repository(f'"{repo.root}"', config) == repo.root.resolve()
    plain = tmp_path / "plain"
    plain.mkdir()
    for path, code in [
        (tmp_path / "missing", "path_not_found"),
        (nested / "file.txt", "path_not_directory"),
        (plain, "repo_not_git"),
    ]:
        with pytest.raises(AppError) as error:
            find_repository(str(path), config)
        assert error.value.code == code
    limited = replace(config, allowed_roots=(plain.resolve(),))
    with pytest.raises(AppError) as error:
        find_repository(str(repo.root), limited)
    assert error.value.code == "path_not_allowed"


@pytest.mark.parametrize(
    ("file", "text"),
    [
        ("config", "[include]\n\tpath = //evil.example/share/x\n"),
        ("config", '[core]\n\texcludesFile = "\\\\\\\\evil.example\\\\x"\n'),
        ("objects/info/alternates", "//evil.example/share/objects\n"),
    ],
)
def test_git_metadata_may_not_point_at_the_network(make_repo, config, file, text):
    repo = make_repo()
    with (repo.root / ".git" / file).open("a", newline="\n") as handle:
        handle.write(text)
    with pytest.raises(AppError) as error:
        find_repository(str(repo.root), config)
    assert error.value.code == "path_not_allowed"


def test_git_file_may_not_point_at_the_network(tmp_path, config):
    (tmp_path / ".git").write_text("gitdir: //evil.example/share/.git\n")
    with pytest.raises(AppError) as error:
        find_repository(str(tmp_path), config)
    assert error.value.code == "path_not_allowed"


def test_ordinary_worktrees_and_network_remotes_still_work(make_repo, tmp_path, config):
    repo = make_repo()
    repo.write("a.txt")
    repo.commit("a")
    repo.git("remote", "add", "origin", "//server/share/repo.git")
    repo.git("worktree", "add", "-q", str(tmp_path / "second"), "-b", "second")
    assert scan(find_repository(str(repo.root), config), config).file_count == 1
    assert scan(find_repository(str(tmp_path / "second"), config), config).branch == "second"


def test_hostile_manifests_do_not_stall_the_scan(make_repo, config):
    import time

    repo = make_repo()
    filler = {"\n": "newlines", " ": "spaces", "a\n": "words", "[": "brackets", "<!--": "comments"}
    for text, folder in filler.items():
        for name in (
            "pubspec.yaml",
            "Gemfile",
            "Makefile",
            "go.mod",
            "README.md",
            "package.json",
            "pyproject.toml",
        ):
            repo.write(f"{folder}/{name}", text * (250_000 // len(text)))
    repo.write("README.md", "<!--" * 60_000)
    start = time.perf_counter()
    scan(repo.root, config)
    assert time.perf_counter() - start < 15
