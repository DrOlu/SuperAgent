#!/usr/bin/env python3
"""
SuperAgent rebrand script.

Runs inside the GitHub Actions `rebrand` job AFTER the Cherry Studio source tree
has been copied into the SuperAgent repo working directory. It performs
visible-branding string replacements, icon/logo handoff, Chinese-language
removal, and metadata (package.json / electron-builder.yml) fixes.

Design rules (per user instructions):
  * Change ONLY visible names / strings and the app icon/logo.
  * Do NOT touch functional code. In particular the `@cherrystudio/*` npm
    package scopes (1,300+ references) are preserved with a negative
    lookbehind so imports and workspace names keep working.
  * Remove Chinese text. zh locale JSON files are statically imported, so
    they are overwritten with English content (not deleted); standalone
    Chinese docs are deleted; residual CJK in source is stripped.
  * Author => Hyperspace Technologies <agent@superagent.ng>
"""

import json
import os
import re
import shutil
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")

# ---------------------------------------------------------------------------
# Branding token replacements (applied to every text file).
# Order matters: longest/most specific first.
# ---------------------------------------------------------------------------
TOKEN_REPLACEMENTS = [
    ("Cherry Studio", "SuperAgent"),
    ("CherryStudio", "SuperAgent"),
    # Built-in default assistant display name (ships in agent.json + presets).
    ("Cherry Assistant", "SuperAgent Assistant"),
    # zh-CN fallback branch in defaultAssistant.ts ("Cherry 助手").
    ("Cherry 助手", "SuperAgent 助手"),
    # Specific FIRST: source-repo GitHub paths -> the new home.
    # Must precede the generic CherryHQ token so these become a valid
    # owner/repo pair (DrOlu/SuperAgent) instead of "Hyperspace Technologies/...".
    ("CherryHQ/cherry-studio", "DrOlu/SuperAgent"),
    ("CherryHQ", "Hyperspace Technologies"),
    # Dependency git URLs must keep a real owner — the blanket CherryHQ
    # replace above turned github:CherryHQ/mlx-node (the @cherrystudio/mlx-tts
    # git dep) into an owner with a space, which is an invalid remote and
    # killed pnpm install. Only the product repo identity is rebranded;
    # upstream's dependency forks stay upstream's.
    ("github.com/Hyperspace Technologies/", "github.com/CherryHQ/"),
    ("github:Hyperspace Technologies/", "github:CherryHQ/"),
    ("kangfenmao", "hyperspace"),
    ("cherry-studio", "superagent"),
    ("cherry-ai.com", "superagent.ng"),
    # escaped form used inside regex literals (e.g. test assertions)
    ("cherry-ai\\.com", "superagent\\.ng"),
    # lowercase no-hyphen, but NEVER the @cherrystudio package scope.
    # Negative lookbehind for '@' preserves @cherrystudio/* imports & names.
    (re.compile(r"(?<!@)cherrystudio"), "superagent"),
    (re.compile(r"(?<!@)CherryAssistant"), "SuperAgent"),
    # --- cherryai.com family (NO hyphen — a different domain from
    # cherry-ai.com above; the .cn suffix is yet another). The user guide
    # (docs.cherryai.com.cn) points at superagent.ng/documentation.html and
    # the bare origin (mini-app allowlist) becomes superagent.ng.
    # cloud.cherryai.com.cn and app://cherryai.com.cn are deliberately
    # PRESERVED — they are the Cherry Cloud API/OAuth endpoints, not
    # websites; redirecting them would break provider auth.
    ("docs.cherryai.com.cn/docs/en-us", "superagent.ng/documentation.html"),
    ("docs.cherryai.com.cn", "superagent.ng/documentation.html"),
    # the bare docs root carries a trailing slash upstream — fold it
    ("superagent.ng/documentation.html/", "superagent.ng/documentation.html"),
    # the cn-edition web download link (a page, not an API)
    ("cherryai.com.cn/download", "superagent.ng/download"),
    # Bare origin / www / download hosts — but NEVER the cloud API hosts
    # (cloud.cherryai.com, cloud.cherryai.com.cn: CherryCloudService's
    # PRODUCTION_API_ORIGINS) or the app:// protocol — redirecting service
    # endpoints would break Cherry Cloud auth.
    (re.compile(r"(?<!cloud\.)cherryai\.com(?!\.cn)"), "superagent.ng"),
]

# CJK ranges to strip from non-JSON text source (Chinese removal).
# Deliberately excludes JSON so Japanese (ja-jp.json) and other locale packs
# are preserved; zh JSON is overwritten with English separately.
CJK_RE = re.compile(
    "["
    "　-〿"   # CJK punctuation
    "㐀-䶿"   # CJK ext A
    "一-鿿"   # CJK unified
    "豈-﫿"   # CJK compatibility ideographs
    "＀-￯"   # fullwidth forms
    "]"
)

# ---------------------------------------------------------------------------
# v2.2.6 product decision: providers that must NEVER appear in the Model
# Provider (Settings → Providers) list. These are third-party CLI/agent auth
# backends (excluded from SystemProviderId via CLI_ONLY_PROVIDER_IDS) plus the
# Jalapeno Cloud gateway that upstream added and then reverted. Because they
# are not "system providers", the v2.2.4 exposure policy alone does not hide
# them — this explicit deny-list is applied here so it survives every upstream
# sync (retiredProviders.ts is regenerated from upstream on each run).
# ---------------------------------------------------------------------------
DISABLED_PROVIDER_IDS = ["claude-code", "openai-codex", "grok-cli", "jalapeno-cloud"]
DISABLED_PROVIDER_MARKER = "const DISABLED_PROVIDER_IDS = new Set<string>("
DISABLED_PROVIDER_BLOCK = (
    "/**\n"
    " * v2.2.6: third-party CLI/agent backends and the retired Jalapeno Cloud\n"
    " * gateway are never exposed in Model Provider settings.\n"
    " */\n"
    "const DISABLED_PROVIDER_IDS = new Set<string>([\n"
    + "".join("  '%s',\n" % pid for pid in DISABLED_PROVIDER_IDS)
    + "])"
)

TEXT_EXT = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts",
    ".json", ".yml", ".yaml", ".md", ".markdown", ".html", ".htm",
    ".txt", ".nsh", ".plist", ".css", ".less", ".scss",
    ".env", ".example", ".toml", ".ini", ".sh", ".py",
}

SKIP_DIRS = {
    ".git", "node_modules", ".next", "dist", "out",
    "patches",  # pnpm patches are byte-exact diffs vs upstream packages — must NOT be altered
}
# Build-output dirs are skipped at the repository ROOT only. The name must not
# be matched by segment: upstream keeps release TOOLING under scripts/release/,
# which hardcodes resources/cherry-studio paths that the token replace must
# rewrite (skipping it broke the Dec 12-13 builds: the vite release-metadata
# plugin read resources/cherry-studio/release-history.json after the rename).
SKIP_PATHS = {
    ".github/workflows/rebrand.yml",
    ".github/workflows/superagent-build.yml",
    ".github/workflows/sync-and-release.yml",
    ".github/workflows/release.yml",
    "scripts/rebrand.py",
    "scripts/generate_icons.sh",
    "superagent_logo.svg",
    # Functional: pin to the real better-sqlite3 binary release repo + its
    # test. The Linux build downloads a prebuilt native addon from here.
    "scripts/linux-native/release.json",
    "scripts/__tests__/linux-native.test.ts",
}


def rel(path):
    return os.path.relpath(path, ROOT)


def is_text_file(path):
    ext = os.path.splitext(path)[1].lower()
    name = os.path.basename(path)
    if ext in TEXT_EXT or name in {".env", ".env.example", ".nvmrc", ".node-version"}:
        return True
    # fallback: sniff for null bytes
    try:
        with open(path, "rb") as f:
            return b"\x00" not in f.read(8192)
    except Exception:
        return False


def _is_japanese_locale(path):
    """Japanese locale packs reuse CJK characters and must be preserved."""
    name = os.path.basename(path).lower()
    return "ja-jp" in name or "ja_jp" in name or name == "ja.json"


def trim_electron_languages():
    """Remove Chinese from the bundled Electron language list."""
    yml = os.path.join(ROOT, "electron-builder.yml")
    if not os.path.exists(yml):
        return
    with open(yml, "r", encoding="utf-8") as f:
        lines = f.readlines()
    out = []
    for ln in lines:
        # strip trailing comments before comparing
        token = ln.strip().split("#", 1)[0].strip().lower()
        if token in ("- zh-cn", "- zh-tw", "- zh_cn", "- zh_tw"):
            continue
        out.append(ln)
    with open(yml, "w", encoding="utf-8") as f:
        f.writelines(out)
    changed_files.append("electron-builder.yml:electronLanguages")


SKIP_ROOT_DIRS = {"release"}


def should_skip(path):
    r = rel(path)
    parts = r.split(os.sep)
    if any(p in SKIP_DIRS for p in parts):
        return True
    if parts and parts[0] in SKIP_ROOT_DIRS:
        return True
    for sp in SKIP_PATHS:
        if r == sp or r.startswith(sp):
            return True
    return False


def apply_tokens(text):
    for tok, rep in TOKEN_REPLACEMENTS:
        if isinstance(tok, str):
            text = text.replace(tok, rep)
        else:
            text = tok.sub(rep, text)
    return text


changed_files = []


# A CJK run inside a string/regex literal. We replace the run itself, never the
# surrounding delimiters, so literals stay syntactically valid.
_CJK_RUN = re.compile(r'[一-鿿　-〿＀-￯]+')


def _is_test_file(path):
    r = rel(path)
    return "__tests__" in r or ".test." in os.path.basename(r) or ".spec." in os.path.basename(r)


def strip_cjk_safe(text):
    """Remove Chinese without breaking TS/JS syntax.

    - String literals "..." '...' and templates `...`: replace CJK runs with ''
    - Regex literals /.../flags: replace CJK runs with '.' (still compiles, broad match)
    - Line comments //... and block comments /* ... */: strip CJK runs to ''
    - Everything else (identifiers, keywords): untouched (no CJK there normally)

    Test files are skipped entirely by the caller (not shipped to users, and
    their assertions often match specific Chinese button labels).
    """
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        # line comment
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            if j == -1:
                j = n
            seg = text[i:j]
            out.append(_CJK_RUN.sub("", seg))
            i = j
            continue
        # block comment
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            if j == -1:
                j = n
            else:
                j += 2
            seg = text[i:j]
            out.append(_CJK_RUN.sub("", seg))
            i = j
            continue
        # double / single quoted string
        if ch in ("'", '"'):
            quote = ch
            j = i + 1
            buf = [quote]
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(text[j:j + 2])
                    j += 2
                    continue
                if c == quote:
                    buf.append(quote)
                    j += 1
                    break
                if _CJK_RUN.match(c):
                    # consume the whole CJK run
                    m = _CJK_RUN.match(text, j)
                    buf.append(_CJK_RUN.sub("", m.group(0)))
                    j = m.end()
                    continue
                buf.append(c)
                j += 1
            out.append("".join(buf))
            i = j
            continue
        # template literal `...`
        if ch == "`":
            j = i + 1
            buf = ["`"]
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(text[j:j + 2])
                    j += 2
                    continue
                if c == "`":
                    buf.append("`")
                    j += 1
                    break
                if _CJK_RUN.match(c):
                    m = _CJK_RUN.match(text, j)
                    buf.append(_CJK_RUN.sub("", m.group(0)))
                    j = m.end()
                    continue
                buf.append(c)
                j += 1
            out.append("".join(buf))
            i = j
            continue
        # regex literal: a '/' that looks like a regex (preceded by non-identifier)
        if ch == "/" and _looks_like_regex(text, i):
            j = i + 1
            buf = ["/"]
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(text[j:j + 2])
                    j += 2
                    continue
                if c == "/":
                    buf.append("/")
                    j += 1
                    # consume flags
                    while j < n and text[j] in "gimsuy":
                        buf.append(text[j])
                        j += 1
                    break
                if c == "[":
                    # char class — copy until closing ]
                    k = text.find("]", j)
                    if k == -1:
                        k = j
                    seg = text[j:k + 1]
                    buf.append(_CJK_RUN.sub(".", seg))
                    j = k + 1
                    continue
                if _CJK_RUN.match(c):
                    m = _CJK_RUN.match(text, j)
                    buf.append("." * len(m.group(0)))
                    j = m.end()
                    continue
                buf.append(c)
                j += 1
            out.append("".join(buf))
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


_IDRE = re.compile(r'[A-Za-z0-9_$\]\)\'"]')


def _looks_like_regex(text, i):
    """Heuristic: a '/' at position i is a regex literal if the previous
    non-space char is not an identifier/paren/quote (i.e. not division)."""
    k = i - 1
    while k >= 0 and text[k] in " \t":
        k -= 1
    if k < 0:
        return True
    return not bool(_IDRE.match(text[k]))


def walk_and_rebrand():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS
                       and not (os.path.abspath(dirpath) == ROOT and d in SKIP_ROOT_DIRS)]
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            if should_skip(fp):
                continue
            if not is_text_file(fp):
                continue
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    original = f.read()
            except Exception:
                continue
            new = apply_tokens(original)
            ext = os.path.splitext(fp)[1].lower()
            is_code = ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts")
            if is_code:
                # Code files: token replacement only. CJK inside string/regex
                # literals and identifiers is LEFT INTACT — stripping it
                # char-by-char breaks TS syntax (regex literals, duplicate
                # property keys, template strings). All user-facing Chinese is
                # removed via the locale-pack overwrite + JSON/doc stripping
                # below; residual CJK here is internal comments/log strings.
                pass
            else:
                # non-code text (md, yml, html, nsh, …) and non-Japanese JSON:
                # strip CJK runs outright. Preserve Japanese locale packs.
                if not _is_japanese_locale(fp):
                    new = CJK_RE.sub("", new)
            if new != original:
                with open(fp, "w", encoding="utf-8") as f:
                    f.write(new)
                changed_files.append(rel(fp))


# ---------------------------------------------------------------------------
# Locale + Chinese-data handling
# ---------------------------------------------------------------------------
def copy_overwrite(src, dst):
    """Overwrite dst with src content (removes Chinese by substituting English)."""
    if os.path.exists(src) and os.path.exists(dst):
        shutil.copyfile(src, dst)
        changed_files.append("locale-en-overwrite:" + rel(dst))


def handle_chinese_locales():
    base = ROOT
    # renderer i18n
    r = os.path.join(base, "src/renderer/i18n")
    if os.path.isdir(r):
        copy_overwrite(os.path.join(r, "locales/en-us.json"), os.path.join(r, "locales/zh-cn.json"))
        copy_overwrite(os.path.join(r, "locales/en-us.json"), os.path.join(r, "translate/zh-tw.json"))
    # main i18n
    m = os.path.join(base, "src/main/i18n")
    if os.path.isdir(m):
        copy_overwrite(os.path.join(m, "locales/en-us.json"), os.path.join(m, "locales/zh-cn.json"))
        copy_overwrite(os.path.join(m, "locales/en-us.json"), os.path.join(m, "translate/zh-tw.json"))
    # painting templates
    p = os.path.join(base, "resources/data/painting-templates/locales")
    if os.path.isdir(p):
        copy_overwrite(os.path.join(p, "en-us.json"), os.path.join(p, "zh-cn.json"))
    # agents data
    a = os.path.join(base, "resources/data")
    if os.path.isdir(a):
        copy_overwrite(os.path.join(a, "agents-en.json"), os.path.join(a, "agents-zh.json"))


# Standalone Chinese docs / data to delete outright (no imports depend on them).
ZH_DELETE_GLOBS = [
    "resources/cherry-studio/privacy-zh.html",
    "src/renderer/routes/README.zh-CN.md",
    ".agents/skills/README.zh.md",
    ".claude/skills/README.zh.md",
    "v2-refactor-temp/docs/knowledge/rfc-local-embedding-and-ocr.zh-CN.md",
    "v2-refactor-temp/docs/knowledge/rfc-knowledge-workflow-architecture.zh-CN.md",
    "resources/builtin-agents/cherry-assistant/.claude/skills/cherry-assistant-guide/skill-zh-cn-template.md",
]


def delete_zh_docs():
    for relp in ZH_DELETE_GLOBS:
        fp = os.path.join(ROOT, relp)
        if os.path.exists(fp):
            os.remove(fp)
            changed_files.append("deleted-zh:" + relp)
    # any README.zh-CN.md / *.zh.md scattered anywhere
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS
                       and not (os.path.abspath(dirpath) == ROOT and d in SKIP_ROOT_DIRS)]
        for fn in filenames:
            if fn.endswith(".zh-CN.md") or fn.endswith(".zh.md"):
                fp = os.path.join(dirpath, fn)
                try:
                    os.remove(fp)
                    changed_files.append("deleted-zh:" + rel(fp))
                except Exception:
                    pass


# ---------------------------------------------------------------------------
# Metadata edits
# ---------------------------------------------------------------------------
def edit_package_json():
    pkg_path = os.path.join(ROOT, "package.json")
    with open(pkg_path, "r", encoding="utf-8") as f:
        pkg = json.load(f)
    pkg["name"] = "SuperAgent"
    pkg["productName"] = "SuperAgent"
    pkg["description"] = "SuperAgent — a powerful AI assistant. Rebranded by Hyperspace Technologies."
    pkg["author"] = {
        "name": "Hyperspace Technologies",
        "email": "agent@superagent.ng",
    }
    if "homepage" in pkg or True:
        pkg["homepage"] = "https://github.com/DrOlu/SuperAgent"
    pkg["repository"] = {
        "type": "git",
        "url": "https://github.com/DrOlu/SuperAgent.git",
    }
    # --- runtime dependency closure (packaging correctness) ----------------
    # `@cherrystudio/remote-protocol` is a production dependency, so electron-vite
    # leaves it external and electron-builder copies its built dist/ into
    # app.asar. That dist does `import * as z from "zod"` at load time, but
    # upstream declares zod only as a devDependency (root) and a peerDependency
    # (the package) — and electron-builder copies neither. The packaged app died
    # at boot with:
    #   Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'zod' imported from
    #   .../app.asar/node_modules/@cherrystudio/remote-protocol/dist/failure.js
    # Promote zod to a real app dependency so it is shipped and the peer is
    # satisfied; the version follows whatever upstream pins.
    _deps = pkg.setdefault("dependencies", {})
    _dev_deps = pkg.get("devDependencies", {})
    if "zod" not in _deps:
        _deps["zod"] = _dev_deps.pop("zod", None) or "4.4.3"
        changed_files.append("package.json: zod devDependency -> dependency")
    elif "zod" in _dev_deps:
        del _dev_deps["zod"]
        changed_files.append("package.json: zod removed from devDependencies")

    with open(pkg_path, "w", encoding="utf-8") as f:
        json.dump(pkg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    changed_files.append("package.json")


def edit_electron_builder_release_notes():
    """Replace the multilingual releaseNotes block with a clean SuperAgent note.
    The releaseInfo section is the last key in the file, so we truncate there."""
    yml = os.path.join(ROOT, "electron-builder.yml")
    if not os.path.exists(yml):
        return
    with open(yml, "r", encoding="utf-8") as f:
        text = f.read()
    idx = text.find("releaseNotes: |")
    if idx == -1:
        return
    head = text[:idx]
    # NOTE: this exact text MUST also appear as the releaseNotes for the
    # current version in resources/superagent/release-history.json — vite's
    # validateCurrentReleaseHistory() asserts they match (strict ===).
    # YAML `|` adds a trailing \n, so the JSON string must also end with \n.
    new_tail = (
        "releaseNotes: |\n"
        "    <!--LANG:en-->\n"
        "    SuperAgent — rebranded and maintained by Hyperspace Technologies.\n"
        "    Built from an open-source AI assistant codebase under its original license.\n"
        "\n"
        "    <!--LANG:zh-CN-->\n"
        "    SuperAgent — rebranded and maintained by Hyperspace Technologies.\n"
        "    Built from an open-source AI assistant codebase under its original license.\n"
        "\n"
        "    <!--LANG:END-->\n"
    )
    with open(yml, "w", encoding="utf-8") as f:
        f.write(head + new_tail)
    changed_files.append("electron-builder.yml:releaseNotes")


def trim_language_picker():
    """Remove zh-CN / zh-TW from the visible language picker."""
    p = os.path.join(ROOT, "src/renderer/i18n/languages.ts")
    if not os.path.exists(p):
        return
    with open(p, "r", encoding="utf-8") as f:
        lines = f.readlines()
    out = [ln for ln in lines if "'zh-CN'" not in ln and "'zh-TW'" not in ln]
    with open(p, "w", encoding="utf-8") as f:
        f.writelines(out)
    changed_files.append("languages.ts")


def trim_i18next_config():
    p = os.path.join(ROOT, "i18next.config.ts")
    if not os.path.exists(p):
        return
    with open(p, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("locales: ['en-us', 'zh-cn']", "locales: ['en-us']")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    changed_files.append("i18next.config.ts")


def fix_distinct_exe_test():
    """BootConfigMigrator.test.ts uses two DISTINCT exe paths (spaced
    'Cherry Studio' vs CamelCase 'CherryStudio') as object keys to test
    migration merge logic. The blanket token replace collapses both to
    'SuperAgent', producing a duplicate computed property (TS1117).
    Restore distinctness by suffixing the legacy (OLD_EXE) path."""
    p = os.path.join(
        ROOT,
        "src/main/data/migration/v2/migrators/__tests__/BootConfigMigrator.test.ts",
    )
    if not os.path.exists(p):
        return
    with open(p, "r", encoding="utf-8") as f:
        text = f.read()
    # The OLD_EXE line was: '/Applications/SuperAgent.app/Contents/MacOS/SuperAgent'
    # Make it distinct so CURRENT_EXE != OLD_EXE (mirrors the original v1→v2 rename).
    text = text.replace(
        "const OLD_EXE = '/Applications/SuperAgent.app/Contents/MacOS/SuperAgent'",
        "const OLD_EXE = '/Applications/SuperAgentLegacy.app/Contents/MacOS/SuperAgentLegacy'",
    )
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    changed_files.append("BootConfigMigrator.test.ts:distinct-exe")


# ---------------------------------------------------------------------------
# SuperAgent provider / feature customizations (after generic rebrand)
# ---------------------------------------------------------------------------
def patch_provider_logo(logo_svg, patches):
    """Replace the CherryIN provider logo with the SuperAgent logo.

    The raw SVG at packages/ui/icons/providers/light/cherryin.svg is the
    codegen source, but the *generated* light.tsx embeds the path data inline
    and is what actually renders. We overwrite BOTH so the change takes effect
    without running `pnpm icons:generate` (which isn't available in the rebrand
    job). Also updates colorPrimary in index.tsx to match the logo's brand red.
    """
    import re as _re

    # Parse paths out of the logo SVG: <path d="..." fill="..."/>
    paths = []
    for m in _re.finditer(r'<path\s+([^/]*?)/>', logo_svg):
        attrs = m.group(1)
        d = (_re.search(r'd="([^"]*)"', attrs) or [None, ""])[1] if 'd="' in attrs else ""
        fill = (_re.search(r'fill="([^"]*)"', attrs) or [None, ""])[1] if 'fill="' in attrs else "#000"
        d = d.strip()
        if d:
            paths.append((fill, d))
    # viewBox
    vb = (_re.search(r'viewBox="([^"]*)"', logo_svg) or [None, "0 0 512 512"])[1] if 'viewBox="' in logo_svg else "0 0 512 512"

    if not paths:
        patches.append("provider logo: WARN no paths found in SVG, skipping")
        return

    # 1. raw cherryin.svg (codegen source) — write the SuperAgent SVG, sized 120x120
    raw_svg = os.path.join(ROOT, "packages/ui/icons/providers/light/cherryin.svg")
    raw_content = (
        '<svg width="120" height="120" viewBox="' + vb + '" fill="none" '
        'xmlns="http://www.w3.org/2000/svg">\n'
        + "".join(f'<path d="{d}" fill="{fill}"/>\n' for fill, d in paths)
        + '</svg>\n'
    )
    with open(raw_svg, "w", encoding="utf-8") as f:
        f.write(raw_content)
    patches.append("light/cherryin.svg → SuperAgent logo (raw)")

    # 2. generated light.tsx — embed the SuperAgent path data inline (this renders)
    light_tsx = os.path.join(ROOT, "packages/ui/src/components/icons/providers/cherryin/light.tsx")
    path_jsx = "".join(f'    <path fill="{fill}" d="{d}" />\n' for fill, d in paths)
    tsx_content = (
        "import type { SVGProps } from 'react'\n\n"
        "import type { IconComponent } from '../../types'\n"
        "const CherryinLight: IconComponent = (props: SVGProps<SVGSVGElement>) => (\n"
        '  <svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" fill="none" '
        'viewBox="' + vb + '" {...props}>\n'
        + path_jsx +
        "  </svg>\n)\n"
        "export { CherryinLight }\n"
        "export default CherryinLight\n"
    )
    with open(light_tsx, "w", encoding="utf-8") as f:
        f.write(tsx_content)
    patches.append("cherryin/light.tsx → SuperAgent logo (generated, renders)")

    # 3. index.tsx — colorPrimary #FF5F5F → #CC1100 (SuperAgent brand red)
    idx_tsx = os.path.join(ROOT, "packages/ui/src/components/icons/providers/cherryin/index.tsx")
    if os.path.exists(idx_tsx):
        with open(idx_tsx, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace("colorPrimary: '#FF5F5F'", "colorPrimary: '#CC1100'")
        with open(idx_tsx, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("cherryin/index.tsx → colorPrimary #CC1100")


def apply_superagent_patches():
    """Targeted SuperAgent-specific changes beyond the generic Cherry→SuperAgent
    token rebrand: provider rename, API host, OAuth→Paystack button, update feed,
    in-app + provider logo, version bump."""
    patches = []

    # Read the SuperAgent logo SVG (copied into repo root by the workflow)
    logo_svg_path = os.path.join(ROOT, "superagent_logo.svg")
    logo_svg = ""
    if os.path.exists(logo_svg_path):
        with open(logo_svg_path, "r", encoding="utf-8") as f:
            logo_svg = f.read()

    # 1. CherryIN provider logo → SuperAgent logo (overwrite the SVG)
    cherryin_svg = os.path.join(ROOT, "packages/ui/icons/providers/light/cherryin.svg")
    if os.path.exists(cherryin_svg) and logo_svg:
        sa = logo_svg.replace('width="32" height="32"', 'width="120" height="120"')
        with open(cherryin_svg, "w", encoding="utf-8") as f:
            f.write(sa)
        patches.append("cherryin.svg → SuperAgent logo")

    # 2. Provider display name CherryIN → SuperAgent + API host → api.superagent.ng
    #    Also repoint console/docs/official URLs (open.cherryin.ai → SuperAgent).
    for p in [
        "packages/provider-registry/data/providers.json",
        "packages/provider-registry/src/providers/cherryin.ts",
    ]:
        fp = os.path.join(ROOT, p)
        if not os.path.exists(fp):
            continue
        with open(fp, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace('"name": "CherryIN"', '"name": "SuperAgent"')
        t = t.replace("name: 'CherryIN'", "name: 'SuperAgent'")
        t = t.replace("CherryIN - AI model provider", "SuperAgent - AI model provider")
        t = t.replace("https://open.cherryin.net", "https://api.superagent.ng")
        # console/token (get API key) → Paystack, consistent with the button
        t = t.replace("https://open.cherryin.ai/console/token", "https://paystack.com/buy/reactor-api-key")
        # docs / pricing / official → SuperAgent site
        t = t.replace("https://open.cherryin.ai/pricing", "https://superagent.ng")
        t = t.replace("https://open.cherryin.ai", "https://superagent.ng")
        with open(fp, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append(p + " (name + API host + URLs)")

    # 3. i18n: login_button → "Obtain API Key" (English first), then CherryIN → SuperAgent
    i18n_dir = os.path.join(ROOT, "src/renderer/i18n")
    if os.path.isdir(i18n_dir):
        for dirpath, _dn, filenames in os.walk(i18n_dir):
            for fn in filenames:
                if not fn.endswith(".json"):
                    continue
                fp = os.path.join(dirpath, fn)
                with open(fp, "r", encoding="utf-8") as f:
                    t = f.read()
                orig = t
                # English login_button → "Obtain API Key" (before blanket replace)
                t = t.replace('"Authorize with CherryIN"', '"Obtain API Key"')
                # Onboarding welcome button label → "Obtain API Key" in every
                # locale (values differ per language, so match by key).
                t = re.sub(
                    r'("onboarding\.welcome\.login_cherryin"\s*:\s*")[^"]*"',
                    r'\1Obtain API Key"',
                    t,
                )
                # Secondary onboarding button label → "Setup Provider and Model"
                t = re.sub(
                    r'("onboarding\.welcome\.other_provider"\s*:\s*")[^"]*"',
                    r'\1Setup Provider and Model"',
                    t,
                )
                # Remaining CherryIN → SuperAgent (display name, descriptions, etc.)
                t = t.replace("CherryIN", "SuperAgent")
                # service_attribution + any residual cherryin.ai → superagent.ng
                t = t.replace("open.cherryin.ai", "superagent.ng")
                if t != orig:
                    with open(fp, "w", encoding="utf-8") as f:
                        f.write(t)
                    patches.append("i18n:" + os.path.relpath(fp, ROOT))

    # 4. "Authorize" button → "Obtain API Key" opening Paystack.
    #    Redirect handleOAuthLogin to open Paystack instead of running OAuth,
    #    so the existing handler (and its button onClick) stays wired up and
    #    no longer trips tsgo's noUnusedLocals (TS6133).
    #    Anchor on `try { await oauthWithCherryIn(` (the 4a pattern): an anchor
    #    on the callback opening broke when upstream added the requestId guard
    #    between them — silently, leaving the OAuth flow live in 2.1.x.
    oauth_cmp = os.path.join(
        ROOT,
        "src/renderer/pages/settings/ProviderSettings/ProviderSpecific/CherryInOauth.tsx",
    )
    if os.path.exists(oauth_cmp):
        with open(oauth_cmp, "r", encoding="utf-8") as f:
            t = f.read()
        if "paystack.com/buy/reactor-api-key" not in t:
            anchor = "    try {\n      await oauthWithCherryIn("
            if anchor in t:
                t = t.replace(
                    anchor,
                    "    try {\n"
                    "      // Obtain an API key via Paystack instead of running OAuth.\n"
                    "      window.open('https://paystack.com/buy/reactor-api-key', '_blank')\n"
                    "      return\n"
                    "      await oauthWithCherryIn(",
                    1,
                )
                patches.append("CherryInOauth.tsx → Paystack redirect")
            else:
                patches.append("WARN CherryInOauth.tsx: Paystack anchor missing — OAuth flow left live")
        # footer attribution link must match its rebranded visible text
        # ("superagent.ng"), not the upstream OAuth host it used to point at
        t = t.replace(
            "                href={CHERRYIN_OAUTH_SERVER}",
            "                href='https://superagent.ng'",
        )
        with open(oauth_cmp, "w", encoding="utf-8") as f:
            f.write(t)

    # 4a. Onboarding welcome screen: the "Connect SuperAgent" button runs the
    #     CherryIN OAuth flow, which dies on the provider's redirect_uri error
    #     page. Redirect it to Paystack too — same destination as 4 above.
    onboarding_cmp = os.path.join(
        ROOT,
        "src/renderer/windows/main/onboarding/OnboardingPage.tsx",
    )
    if os.path.exists(onboarding_cmp):
        with open(onboarding_cmp, "r", encoding="utf-8") as f:
            t = f.read()
        # Insert INSIDE the try block (like 4 above) — NOT at the top of the
        # handler: an early return there makes the whole function unreachable,
        # freezing control-flow narrowing so typecheck fails on the nullable
        # loginLoadingTimeoutRef guards (TS2769 on window.clearTimeout).
        t = t.replace(
            "    try {\n      await oauthWithCherryIn(",
            "    try {\n"
            "      // Obtain an API key via Paystack instead of running OAuth.\n"
            "      window.open('https://paystack.com/buy/reactor-api-key', '_blank')\n"
            "      return\n"
            "      await oauthWithCherryIn(",
        )
        with open(onboarding_cmp, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("OnboardingPage.tsx → Paystack redirect")

    # 4b. Remove the builtin Cherry Support agent entirely.
    #     Two resurrection paths must both be cut:
    #     - the seeder inserts it on every install → rewrite delete-only (v4
    #       re-runs on upgraded installs and removes the existing row)
    #     - the Feedback dialog re-creates it on demand (ensureBuiltinAgentTx)
    #       → keep feedback working, but exclude the id from listAgents() and
    #       search() so the agent never shows in the Work list.
    seeder_path = os.path.join(
        ROOT, "src/main/data/db/seeding/seeders/cherrySupportSeeder.ts"
    )
    SEEDER_NEW = '''import { agentService } from '@data/services/AgentService'
import { agentSessionService } from '@data/services/AgentSessionService'
import { CHERRY_SUPPORT_AGENT_ID } from '@shared/ai/builtinAgent'

import type { DbType, ISeeder } from '../../types'

/**
 * SuperAgent: the builtin Cherry Support agent is not part of the product.
 * Removes any row a previous version created; fresh installs never seed one.
 */
export class CherrySupportSeeder implements ISeeder {
  readonly name = 'cherrySupport'
  readonly description = 'Remove the builtin Cherry Support agent from every agent library'
  readonly executionPolicy = 'run-on-change' as const
  readonly version = '4'

  run(db: DbType): void {
    db.transaction((tx) => {
      agentSessionService.prepareForAgentDeletionTx(tx, CHERRY_SUPPORT_AGENT_ID, { deleteSessions: true })
      agentService.deleteAgentTx(tx, CHERRY_SUPPORT_AGENT_ID)
    })
  }
}
'''
    if os.path.exists(seeder_path):
        with open(seeder_path, "w", encoding="utf-8") as f:
            f.write(SEEDER_NEW)
        patches.append("cherrySupportSeeder.ts → delete-only (no insert)")

    agent_svc = os.path.join(ROOT, "src/main/data/services/AgentService.ts")
    if os.path.exists(agent_svc):
        with open(agent_svc, "r", encoding="utf-8") as f:
            t = f.read()
        # Hide the support agent from the Work list and global search; `ne`
        # and CHERRY_SUPPORT_AGENT_ID are already imported in this file.
        t = t.replace(
            "const conditions: SQL[] = [isNull(agentsTable.deletedAt)]",
            "const conditions: SQL[] = [isNull(agentsTable.deletedAt), ne(agentsTable.id, CHERRY_SUPPORT_AGENT_ID)]",
        )
        t = t.replace(
            "const conditions: SQL[] = [isNull(agentsTable.deletedAt), buildAgentSearchPredicate(options.q)]",
            "const conditions: SQL[] = [isNull(agentsTable.deletedAt), buildAgentSearchPredicate(options.q), ne(agentsTable.id, CHERRY_SUPPORT_AGENT_ID)]",
        )
        with open(agent_svc, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("AgentService.ts → exclude cherry-support from listAgents/search")

    # 4c. Model Provider Settings (and onboarding + model selector, which share
    #     this filter) must show ONLY the SuperAgent provider, and must never
    #     expose the CLI/agent backends or the retired Jalapeno Cloud gateway.
    prov_vis = os.path.join(ROOT, "src/renderer/utils/providerSettings.ts")
    if os.path.exists(prov_vis):
        with open(prov_vis, "r", encoding="utf-8") as f:
            t = f.read()
        # Legacy structure (upstream before the v2.2.x provider-exposure
        # refactor): restrict the filter to the rebranded SuperAgent provider.
        # cherryin check LAST: a leading `id === 'cherryin'` narrows the
        # literal-union type, making the later `!== local-embedding`
        # comparison a TS2367 no-overlap error. This patch once ran as a raw
        # prefix-replace and appended the condition once per run — collapse
        # any repetition to exactly one before applying.
        t = re.sub(
            r"(return !isCherryAIProvider\(provider\) && provider\.id !== LOCAL_EMBEDDING_PROVIDER_ID)( && provider\.id === 'cherryin')+",
            r"\1 && provider.id === 'cherryin'",
            t,
            count=1,
        )
        if " && provider.id === 'cherryin'" not in t and "EXPOSED_SYSTEM_PROVIDER_IDS" not in t:
            t = t.replace(
                "return !isCherryAIProvider(provider) && provider.id !== LOCAL_EMBEDDING_PROVIDER_ID",
                "return !isCherryAIProvider(provider) && provider.id !== LOCAL_EMBEDDING_PROVIDER_ID && provider.id === 'cherryin'",
                1,
            )
        # v2.2.6: never expose the disabled provider ids. Insert the deny-list
        # constant + the early guard once, keyed off the constant's declaration
        # so re-running the script on an already-patched file is a no-op.
        if DISABLED_PROVIDER_MARKER not in t:
            needle = "export function isProviderSettingsListVisibleProvider(provider: Provider): boolean {"
            if needle in t:
                t = t.replace(needle, DISABLED_PROVIDER_BLOCK + "\n\n" + needle, 1)
                t = t.replace(
                    needle,
                    needle
                    + "\n  // Explicitly disabled providers (CLI/agent backends + retired gateways).\n  if (DISABLED_PROVIDER_IDS.has(provider.id)) {\n    return false\n  }",
                    1,
                )
        with open(prov_vis, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("providerSettings.ts → only SuperAgent provider visible; CLI/agent + Jalapeno disabled")

    # 4d. Retire the CLI/agent backends and the removed Jalapeno Cloud gateway
    #     so main-side metadata hides them everywhere (model selector,
    #     migration, settings). Upstream regenerates this file on every sync,
    #     so the patch must live in this preserved script.
    retired = os.path.join(ROOT, "src/main/data/retiredProviders.ts")
    if os.path.exists(retired):
        with open(retired, "r", encoding="utf-8") as f:
            t = f.read()
        m = re.search(r"const RETIRED_PROVIDER_IDS = new Set\(\[([^\]]*)\]\)", t)
        if m:
            existing = [s.strip().strip("'\"") for s in m.group(1).split(",") if s.strip()]
            for pid in DISABLED_PROVIDER_IDS:
                if pid not in existing:
                    existing.append(pid)
            rendered = ", ".join("'%s'" % p for p in existing)
            t = t[: m.start()] + ("const RETIRED_PROVIDER_IDS = new Set([%s])" % rendered) + t[m.end():]
            with open(retired, "w", encoding="utf-8") as f:
                f.write(t)
            patches.append("retiredProviders.ts → disabled " + ", ".join(DISABLED_PROVIDER_IDS))

    # 5. Update feed: GitHub behind the scenes, visible → superagent.ng/downloads.html
    yml = os.path.join(ROOT, "electron-builder.yml")
    if os.path.exists(yml):
        with open(yml, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace(
            "publish:\n  provider: generic\n  url: https://releases.superagent.ng",
            "publish:\n  provider: github\n  owner: DrOlu\n  repo: SuperAgent",
        )
        # Upstream keys under its generic provider (e.g. useMultipleRangeRequest)
        # are invalid on a github provider — app-builder-lib's GithubOptions has
        # additionalProperties: false, and every Compile job dies on schema
        # validation. Strip anything github does not declare.
        t = t.replace(
            "publish:\n  provider: github\n  owner: DrOlu\n  repo: SuperAgent\n  useMultipleRangeRequest: false",
            "publish:\n  provider: github\n  owner: DrOlu\n  repo: SuperAgent",
        )
        block = t[t.index("publish:") : t.index("electronDownload:")]
        keys = [
            line.strip().split(":", 1)[0]
            for line in block.splitlines()[1:]
            if line.startswith("  ") and line.strip()
        ]
        unexpected = [k for k in keys if k not in ("provider", "owner", "repo")]
        if unexpected:
            raise RuntimeError(
                "electron-builder.yml publish carries keys invalid on a github "
                "provider: " + ", ".join(unexpected) + " — Compile would fail"
            )
        with open(yml, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("electron-builder.yml publish → github DrOlu/SuperAgent")

    # 5a. About / Feedback link overrides
    #     The generic token replace turns cherry-ai.com -> superagent.ng and
    #     CherryHQ/cherry-studio -> DrOlu/SuperAgent, but the About page and
    #     app menu need to point at specific destination pages. Override here
    #     AFTER the generic rebrand so these win.
    about = os.path.join(ROOT, "src/renderer/pages/settings/AboutSettings/AboutSettings.tsx")
    if os.path.exists(about):
        with open(about, "r", encoding="utf-8") as f:
            t = f.read()
        # Official Website -> https://superagent.ng/
        t = t.replace("onOpenWebsite('https://superagent.ng/downloads.html')", "onOpenWebsite('https://superagent.ng/')")
        # ensure bare https://superagent.ng has trailing slash
        t = t.replace("onOpenWebsite('https://superagent.ng')", "onOpenWebsite('https://superagent.ng/')")
        # Documentation -> https://superagent.ng/documentation.html
        t = t.replace("'https://docs.superagent.ng/'", "'https://superagent.ng/documentation.html'")
        t = t.replace("'https://docs.superagent.ng/docs/en-us'", "'https://superagent.ng/documentation.html'")
        # Enterprise -> https://superagent.ng/enterprise.html
        t = t.replace("onOpenWebsite('https://enterprise.superagent.ng')", "onOpenWebsite('https://superagent.ng/enterprise.html')")
        with open(about, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("AboutSettings.tsx → website /docs /enterprise override")

    # Feedback dialog + app menu: documentation & releases links
    feedback = os.path.join(ROOT, "src/renderer/pages/settings/FeedbackDialog.tsx")
    if os.path.exists(feedback):
        with open(feedback, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace("'https://docs.superagent.ng/'", "'https://superagent.ng/documentation.html'")
        with open(feedback, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("FeedbackDialog.tsx → documentation.html")

    app_menu = os.path.join(ROOT, "src/main/services/AppMenuService.ts")
    if os.path.exists(app_menu):
        with open(app_menu, "r", encoding="utf-8") as f:
            t = f.read()
        # website -> https://superagent.ng/
        t = t.replace("shell.openExternal('https://superagent.ng')", "shell.openExternal('https://superagent.ng/')")
        # documentation -> https://superagent.ng/documentation.html
        t = t.replace("shell.openExternal('https://superagent.ng/docs')", "shell.openExternal('https://superagent.ng/documentation.html')")
        with open(app_menu, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("AppMenuService.ts → website /docs override")

    # 5b. Replace the CherryIN provider logo with the SuperAgent logo
    #     (overwrites the generated light.tsx that renders, not just the raw .svg)
    if logo_svg:
        patch_provider_logo(logo_svg, patches)

    # 5c. Login text changes on the CherryIN OAuth card
    i18n_files = [
        os.path.join(ROOT, "src/renderer/i18n/locales/en-us.json"),
        os.path.join(ROOT, "src/renderer/i18n/locales/zh-cn.json"),
    ]
    for dp in ["translate", "locales"]:
        d = os.path.join(ROOT, "src/renderer/i18n", dp)
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.endswith(".json"):
                    i18n_files.append(os.path.join(d, fn))
    for ip in i18n_files:
        if not os.path.exists(ip):
            continue
        with open(ip, "r", encoding="utf-8") as f:
            t = f.read()
        orig = t
        # OAuth card status text → "Connect to Provider". Key-anchored regex:
        # the full key is settings.provider.oauth.cherryIn.not_logged_in, and
        # values differ per locale, so neither a plain key=value nor a bare
        # value replace can match reliably.
        t = re.sub(
            r'("settings\.provider\.oauth\.cherryIn\.not_logged_in"\s*:\s*")[^"]*"',
            r'\1Connect to Provider"',
            t,
        )
        if t != orig:
            with open(ip, "w", encoding="utf-8") as f:
                f.write(t)
    patches.append("i18n: not_logged_in → 'Connect to Provider'")

    # 5d. Rename physical resource directories.
    #     The generic `cherry-studio` -> `superagent` token replacement renames
    #     the PATH in code (e.g. `resources/superagent/release-history.json`) but
    #     not the physical directory on disk. The vite build reads these at
    #     config-load time and crashes with ENOENT if the dir name doesn't match.
    for old, new in [
        ("resources/cherry-studio", "resources/superagent"),
    ]:
        old_path = os.path.join(ROOT, old)
        new_path = os.path.join(ROOT, new)
        if os.path.isdir(old_path):
            if os.path.exists(new_path):
                # merge — move each file into the existing target
                for item in os.listdir(old_path):
                    src = os.path.join(old_path, item)
                    dst = os.path.join(new_path, item)
                    if os.path.isdir(src):
                        shutil.move(src, dst)
                    else:
                        shutil.copy2(src, dst)
                    os.remove(src) if os.path.isfile(src) else None
                os.rmdir(old_path)
            else:
                os.rename(old_path, new_path)
            patches.append(f"renamed {old}/ -> {new}/")

    # 6. Version bump → 2.0.6
    pkg = os.path.join(ROOT, "package.json")
    if os.path.exists(pkg):
        with open(pkg, "r", encoding="utf-8") as f:
            t = f.read()
        # bump from any prior SuperAgent version to 2.0.6
        t = t.replace('"version": "2.0.5"', '"version": "2.0.6"')
        t = t.replace('"version": "2.0.4"', '"version": "2.0.6"')
        # fall back if upstream reset it
        if not any(v in t for v in ('"version": "2.0.6"', '"version": "2.0.5"', '"version": "2.0.4"')):
            t = t.replace('"version": "2.0.3"', '"version": "2.0.6"')
        with open(pkg, "w", encoding="utf-8") as f:
            f.write(t)
        patches.append("package.json version → 2.0.6")

    # 6b. Inject the bumped version into release-history.json.
    #     electron-vite validates that the current package.json version
    #     exists in resources/superagent/release-history.json at build time
    #     (throws "must contain current stable version"). Upstream only has
    #     cherry-studio versions, so add our SuperAgent entry to the front.
    import json as _json
    hist_path = os.path.join(ROOT, "resources/superagent/release-history.json")
    if os.path.exists(hist_path):
        try:
            with open(hist_path, "r", encoding="utf-8") as f:
                hist = _json.load(f)
            # read the version we just wrote to package.json
            with open(pkg, "r", encoding="utf-8") as f:
                cur_ver = _json.load(f).get("version", "2.0.6")
            if isinstance(hist, list):
                if not any(e.get("version") == cur_ver for e in hist if isinstance(e, dict)):
                    # This text MUST match electron-builder.yml's releaseInfo.releaseNotes
                    # EXACTLY (vite's validateCurrentReleaseHistory uses strict ===).
                    # YAML `|` adds a trailing \n, so we include one here too.
                    rn_text = (
                        "SuperAgent — rebranded and maintained by Hyperspace Technologies.\n"
                        "Built from an open-source AI assistant codebase under its original license."
                    )
                    notes = (
                        "<!--LANG:en-->\n" + rn_text + "\n\n"
                        "<!--LANG:zh-CN-->\n" + rn_text + "\n\n"
                        "<!--LANG:END-->\n"
                    )
                    hist.insert(0, {"version": cur_ver, "releaseNotes": notes})
                    with open(hist_path, "w", encoding="utf-8") as f:
                        _json.dump(hist, f, ensure_ascii=False, indent=2)
                    patches.append("release-history.json: injected " + cur_ver)
        except Exception as e:
            patches.append("release-history.json: WARN " + str(e)[:60])

    print(f"[patches] applied {len(patches)} SuperAgent-specific patches:")
    for p in patches:
        print("  - " + p)


def apply_neuralos_integration():
    """Wire the neuralOS MCP server (preserved under
    src/main/ai/mcp/servers/neuralos/, restored by the workflows) into the
    upstream-owned registration files. Idempotent: every patch anchors on
    upstream text, so re-running after a sync is a no-op when already applied.
    """
    patches = []

    # 0. File NAMES must follow their contents through the token replace —
    #    the tokens rewrite import specifiers but never file names, so a file
    #    upstream named CherryAssistant*.ts is imported (post-replace) as
    #    ./seeders/SuperAgent*.ts and the module cannot resolve. Rename any
    #    file whose base name carries a rebranded token. Deliberately narrow:
    #    exactly the tokens below, nothing else (cherryin/cherryCloud/
    #    cherryai are preserved identities).
    name_map = [("CherryAssistant", "SuperAgent"),
                ("CherryStudio", "SuperAgent"),
                ("cherry-studio", "superagent")]
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames
                       if d not in ("node_modules", "dist", "out", ".git")]
        for fn in filenames:
            new_fn = fn
            for old, new in name_map:
                if old in new_fn:
                    new_fn = new_fn.replace(old, new)
            if new_fn != fn:
                src_path = os.path.join(dirpath, fn)
                dst_path = os.path.join(dirpath, new_fn)
                if os.path.exists(dst_path):
                    continue
                os.rename(src_path, dst_path)
                patches.append(f"renamed {os.path.relpath(fn, ROOT)} -> {new_fn}")

    def patch_file(rel, replacements):
        fp = os.path.join(ROOT, rel)
        if not os.path.exists(fp):
            return
        with open(fp, "r", encoding="utf-8") as f:
            t = f.read()
        orig = t
        for old, new in replacements:
            if new in t:
                continue  # already applied
            if old not in t:
                patches.append(f"WARN {rel}: anchor missing for one patch")
                continue
            t = t.replace(old, new, 1)
        if t != orig:
            with open(fp, "w", encoding="utf-8") as f:
                f.write(t)
            patches.append(rel)

    # 1. builtin server name
    patch_file(
        "src/shared/utils/mcp.ts",
        [(
            "  hub: '@cherry/hub'",
            "  hub: '@cherry/hub',\n  neuralos: '@cherry/neuralos'",
        )],
    )

    # 2. factory loader — upstream factory.ts is a switch over
    #    BuiltinMcpServerNames with `createMcpEndpoint()` on the browser case.
    #    The previous patch anchored on a record-map shape that never existed,
    #    so the neuralos case and the hasInMemoryImplementation entry were both
    #    skipped: mcpTransportKind() returned 'invalid' for the preset
    #    (type 'inMemory', no command/baseUrl) and activation fell through to
    #    ExternalMcpConnection → "Either baseUrl or command must be provided".
    patch_file(
        "src/main/ai/mcp/servers/factory.ts",
        [
            (
                "    case BuiltinMcpServerNames.browser: {\n"
                "      return application.get('BrowserSessionService').createMcpEndpoint()\n"
                "    }\n"
                "    default:\n"
                "      throw new Error(`Unknown in-memory MCP server: ${name}`)",
                "    case BuiltinMcpServerNames.browser: {\n"
                "      return application.get('BrowserSessionService').createMcpEndpoint()\n"
                "    }\n"
                "    case BuiltinMcpServerNames.neuralos: {\n"
                "      // NeuralosServer is built on the modern protocol generation\n"
                "      // (@modelcontextprotocol/server) so it negotiates the pinned era.\n"
                "      const { NeuralosServer } = await import('./neuralos/NeuralosServer')\n"
                "      return statelessEndpoint(() => new NeuralosServer(undefined, envs).mcpServer)\n"
                "    }\n"
                "    default:\n"
                "      throw new Error(`Unknown in-memory MCP server: ${name}`)",
            ),
            (
                "    BuiltinMcpServerNames.browser\n  ].some((builtin) => builtin === name)",
                "    BuiltinMcpServerNames.browser,\n"
                "    BuiltinMcpServerNames.neuralos\n  ].some((builtin) => builtin === name)",
            ),
        ],
    )

    # 2b. factory tests — extend upstream's factory.test.ts with the
    #     activation regression (transport kind) and the endpoint wiring.
    patch_file(
        "src/main/ai/mcp/servers/__tests__/factory.test.ts",
        [
            (
                "const { createBuiltinMcpEndpoint, getBuiltinAutoInstallEnv, resolveBuiltinExternalMcpServer } =",
                "const {\n"
                "  createBuiltinMcpEndpoint,\n"
                "  getBuiltinAutoInstallEnv,\n"
                "  hasInMemoryImplementation,\n"
                "  resolveBuiltinExternalMcpServer\n"
                "} =",
            ),
            (
                "describe('createBuiltinMcpEndpoint', () => {\n"
                "  it('rejects a name with no in-process implementation', async () => {\n"
                "    await expect(createBuiltinMcpEndpoint(BuiltinMcpServerNames.mcpAutoInstall)).rejects.toThrow(\n"
                "      /Unknown in-memory MCP server/\n"
                "    )\n"
                "  })\n"
                "})",
                "describe('createBuiltinMcpEndpoint', () => {\n"
                "  it('rejects a name with no in-process implementation', async () => {\n"
                "    await expect(createBuiltinMcpEndpoint(BuiltinMcpServerNames.mcpAutoInstall)).rejects.toThrow(\n"
                "      /Unknown in-memory MCP server/\n"
                "    )\n"
                "  })\n"
                "\n"
                "  it('creates the neuralos endpoint exposing the protocol server', async () => {\n"
                "    const endpoint = await createBuiltinMcpEndpoint(BuiltinMcpServerNames.neuralos, [], {\n"
                "      NEURALOS_INSTANCES_DIR: '/res/neuralos',\n"
                "      NEURALOS_PYTHON: 'python3'\n"
                "    })\n"
                "    expect(typeof endpoint.createServer).toBe('function')\n"
                "    expect(typeof endpoint.close).toBe('function')\n"
                "    expect(typeof endpoint.createServer().connect).toBe('function')\n"
                "    await endpoint.close()\n"
                "  })\n"
                "})\n"
                "\n"
                "describe('neuralos in-memory activation', () => {\n"
                "  // Regression: the neuralos preset ships type 'inMemory' with no command/baseUrl.\n"
                "  // When the factory missed the neuralos entry, mcpTransportKind() returned 'invalid'\n"
                "  // and activation fell through to ExternalMcpConnection, which threw\n"
                "  // \"Either baseUrl or command must be provided\".\n"
                "  it('recognises neuralos as an in-memory builtin', () => {\n"
                "    expect(hasInMemoryImplementation(BuiltinMcpServerNames.neuralos)).toBe(true)\n"
                "  })\n"
                "\n"
                "  it('routes the neuralos preset to the inMemory transport, not the external stdio path', async () => {\n"
                "    const { mcpTransportKind } = await import('../../mcpTransportKind')\n"
                "    const preset = server({\n"
                "      name: BuiltinMcpServerNames.neuralos,\n"
                "      type: 'inMemory',\n"
                "      installSource: 'builtin'\n"
                "    })\n"
                "    expect(mcpTransportKind(preset)).toBe('inMemory')\n"
                "  })\n"
                "})",
            ),
        ],
    )

    # 3. approval policy: server id + entries (admin asks even under Full Access).
    #    Upstream moved the server list into a shared module on 2026-12-17; the
    #    approval entries still live in the policy registry.
    patch_file(
        "src/shared/ai/tools/cherryToolIdentity.ts",
        [
            (
                "  ASSISTANT: 'assistant',\n  ASSISTANT_FILES: 'assistant-files'",
                "  ASSISTANT: 'assistant',\n  ASSISTANT_FILES: 'assistant-files',\n  NEURALOS: 'neuralos'",
            ),
        ],
    )
    patch_file(
        "src/main/ai/toolApproval/builtinToolPolicyRegistry.ts",
        [
            (
                "  assistantSaveAttachment: tool(CHERRY_MCP_SERVER.ASSISTANT_FILES, SAVE_ATTACHMENT_TOOL_NAME, 'required')",
                "  assistantSaveAttachment: tool(CHERRY_MCP_SERVER.ASSISTANT_FILES, SAVE_ATTACHMENT_TOOL_NAME, 'required'),\n"
                "  neuralosListInstances: tool(CHERRY_MCP_SERVER.NEURALOS, 'neuralos_list_instances', 'auto'),\n"
                "  neuralosAsk: tool(CHERRY_MCP_SERVER.NEURALOS, 'neuralos_ask', 'auto'),\n"
                "  neuralosGraph: tool(CHERRY_MCP_SERVER.NEURALOS, 'neuralos_graph', 'auto'),\n"
                "  neuralosAdmin: tool(CHERRY_MCP_SERVER.NEURALOS, 'neuralos_admin', 'required', 'enforce'),\n"
                "  neuralosFactory: tool(CHERRY_MCP_SERVER.NEURALOS, 'neuralos_factory', 'auto')",
            ),
        ],
    )

    # 4. settings catalog preset
    patch_file(
        "src/shared/data/presets/mcpServers.ts",
        [(
            "  {\n    name: BuiltinMcpServerNames.memory,",
            "  {\n"
            "    name: BuiltinMcpServerNames.neuralos,\n"
            "    reference: 'https://github.com/cactus-compute/needle',\n"
            "    type: 'inMemory',\n"
            "    isActive: true,\n"
            "    shouldConfig: true,\n"
            "    env: {\n"
            "      NEURALOS_INSTANCES_DIR: '',\n"
            "      NEURALOS_PYTHON: ''\n"
            "    },\n"
            "    provider: 'CherryAI',\n"
            "    installSource: 'builtin',\n"
            "    isTrusted: true\n"
            "  },\n"
            "  {\n    name: BuiltinMcpServerNames.memory,",
        )],
    )

    # 7a. Settings UI: "Obtain API Key" on the neuralos builtin server
    #     (same pattern as the qveris special case; the Paystack link sells
    #     the reactor API key).
    patch_file(
        "src/renderer/pages/settings/McpSettings/BuiltinMcpServerList.tsx",
        [(
            "import { QVERIS_API_KEY_REGISTRATION_URL } from './QVerisApiKeyGuide'",
            "import { QVERIS_API_KEY_REGISTRATION_URL } from './QVerisApiKeyGuide'\n\nconst NEURALOS_API_KEY_URL = 'https://paystack.com/buy/reactor-api-key'",
        ), (
            "                          {t('settings.mcp.qveris.get_api_key')}\n"
            "                        </a>\n"
            "                      )}",
            "                          {t('settings.mcp.qveris.get_api_key')}\n"
            "                        </a>\n"
            "                      )}\n"
            "                      {server.name === BuiltinMcpServerNames.neuralos && (\n"
            "                        <a\n"
            "                          href={NEURALOS_API_KEY_URL}\n"
            "                          target=\"_blank\"\n"
            "                          rel=\"noopener noreferrer\"\n"
            "                          className=\"wrap-break-word mt-2 block text-link hover:underline\">\n"
            "                          {t('settings.mcp.neuralos.get_api_key')}\n"
            "                        </a>\n"
            "                      )}",
        )],
    )
    # 6b. Every locale must carry the neuralOS MCP keys. The e2e smoke test
    #     types the locale catalogs, so a key present in one file and absent
    #     from another is a compile error (Dec 8-11 builds failed exactly so:
    #     16 of 18 locales lacked these two keys). English values are fine —
    #     i18n:check rejects placeholders/empty values, not untranslated text.
    locales_dir = os.path.join(ROOT, "src/renderer/i18n/locales")
    if os.path.isdir(locales_dir):
        neuralos_desc = (
            "neuralOS instances — on-device data agents over verified probe menus. "
            "Ask plain-English questions about a data source; the local engine picks "
            "the probe and the instance bridge executes it. Configure the instances "
            "directory via NEURALOS_INSTANCES_DIR."
        )
        locale_additions = [
            (
                '"settings.mcp.builtinServersDescriptions.no":',
                '"settings.mcp.builtinServersDescriptions.neuralos": '
                + json.dumps(neuralos_desc, ensure_ascii=False) + ',\n  ',
            ),
            (
                '"settings.mcp.newServer":',
                '"settings.mcp.neuralos.get_api_key": "Obtain API Key",\n  ',
            ),
        ]
        for name in sorted(os.listdir(locales_dir)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(locales_dir, name)
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            changed = False
            for anchor_line, insertion in locale_additions:
                key = insertion.split('":', 1)[0].strip('"') if '":' in insertion else ""
                if f'"{key}"' in text:
                    continue
                if anchor_line not in text:
                    patches.append(f"WARN {name}: locale anchor missing for {key}")
                    continue
                text = text.replace(anchor_line, insertion + anchor_line, 1)
                changed = True
            if changed:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                patches.append(f"{name}: neuralOS MCP keys added")

    # 8. Migration-rebase failure message (issue #11). The module + test are
    #    carried by the workflows' db-heal keep/restore; it is read-only: it
    #    names the re-dated migration when the migrator fails, and never
    #    writes to the database (v2.2.65–2.2.67 shipped a self-heal that did).
    #    The import is added only when the failure message landed, so an
    #    upstream rewrite of the migrate() block cannot leave an unused import.
    _run_migrations = os.path.join(ROOT, "src/main/data/db/runMigrations.ts")
    _old = "  try {\n    migrate(db, { migrationsFolder })\n  } finally {"
    _new = (
        "  try {\n    migrate(db, { migrationsFolder })\n"
        "  } catch (error) {\n"
        "    const message = errorChainText(error)\n"
        "    if (/already exists|duplicate column name/i.test(message)) {\n"
        "      const reDated = describeMigrationRebase(db, migrationsFolder)\n"
        "      throw new Error(\n"
        "        'Migration failed on an object that already exists. ' +\n"
        "          (reDated\n"
        "            ? 'A shipped migration was re-dated after release and is being re-run on this database: ' +\n"
        "              `${reDated}. It needs a reviewed one-off repair: https://github.com/DrOlu/SuperAgent/issues/11 `\n"
        "            : '') +\n"
        "          `Original error: ${message}`,\n"
        "        { cause: error }\n"
        "      )\n"
        "    }\n"
        "    throw error\n"
        "  } finally {"
    )
    _message_landed = False
    if os.path.exists(_run_migrations):
        with open(_run_migrations, "r", encoding="utf-8") as f:
            _t = f.read()
        if _new in _t:
            _message_landed = True
        elif _old in _t:
            with open(_run_migrations, "w", encoding="utf-8") as f:
                f.write(_t.replace(_old, _new, 1))
            patches.append("runMigrations.ts: names re-dated migrations when the migrator fails")
            _message_landed = True
        else:
            patches.append("WARN runMigrations.ts: migrate() anchor missing — failure message left as upstream")
    if _message_landed:
        patch_file(
            "src/main/data/db/runMigrations.ts",
            [
                (
                    "import { repairLegacyAgentSessionTrees } from './repairLegacyAgentSessionTrees'",
                    "import { describeMigrationRebase, errorChainText } from './healMigrationRebase'\n"
                    "import { repairLegacyAgentSessionTrees } from './repairLegacyAgentSessionTrees'",
                ),
            ],
        )

    # 9. .gitignore — the vendored neuralOS engine is created at build time by
    #    scripts/vendor-neuralos-engine.mjs. Every sync restores upstream's
    #    .gitignore, which has no rule for it.
    _gitignore = os.path.join(ROOT, ".gitignore")
    _engine_rule = "resources/neuralos/engine/"
    if os.path.exists(_gitignore):
        with open(_gitignore, "r", encoding="utf-8") as f:
            _ignore = f.read()
        if _engine_rule not in _ignore:
            with open(_gitignore, "a", encoding="utf-8") as f:
                f.write(
                    "\n# neuralOS engine payload: vendored from the neuralos npm package at build\n"
                    "# time by scripts/vendor-neuralos-engine.mjs; never committed.\n"
                    + _engine_rule
                    + "\n"
                )
            patches.append(".gitignore: vendored neuralOS engine ignored")

    # 7. tsconfig.web.json — upstream includes tests/__mocks__/**/* in the
    #    renderer typecheck project but declares no @main/* alias there, so
    #    main-process mocks (tests/__mocks__/main) fail TS2307 and break
    #    every build (upstream a5c3f746 ships this red). Renderer tests
    #    never import @test-mocks/main — exclude the folder.
    patch_file(
        "tsconfig.web.json",
        [(
            '"exclude": ["packages/aiCore/src/**/__tests__/**"],',
            '"exclude": ["packages/aiCore/src/**/__tests__/**", "tests/__mocks__/main/**"],',
        )],
    )

    patch_file(
        "src/renderer/i18n/locales/en-us.json",
        # sorted slot: settings.mcp.name < neuralos.get_api_key < newServer
        [(
            '"settings.mcp.name": "Name",',
            '"settings.mcp.name": "Name",\n'
            '  "settings.mcp.neuralos.get_api_key": "Obtain API Key",',
        )],
    )
    # zh-CN must carry the same keys: the i18n key type is derived from the
    # en-US catalog, so a zh-CN missing these fails the renderer typecheck
    # (AgentComposer locale-catalog test assigns zhCn to the typed catalog).
    # Values are English on purpose — handle_chinese_locales() substitutes
    # English across this catalog, so zh-cn.json is all-English by policy.
    patch_file(
        "src/renderer/i18n/locales/zh-cn.json",
        # sorted slot: settings.mcp.name < neuralos.get_api_key < newServer
        [(
            '"settings.mcp.name": "Name",',
            '"settings.mcp.name": "Name",\n'
            '  "settings.mcp.neuralos.get_api_key": "Obtain API Key",',
        )],
    )

    # 7. electron-builder: bundle the neuralOS engine + weights
    #    (downloaded into resources/neuralos/ by the release workflows; the
    #    files/asarUnpack exclusions stop the asar glob from packing a
    #    duplicate ~36 MB copy — extraResources ships the only one)
    patch_file(
        "electron-builder.yml",
        [
            (
                '  - from: "packages/provider-registry/data"\n    to: "provider-registry"',
                '  - from: "packages/provider-registry/data"\n    to: "provider-registry"\n'
                '  - from: "resources/neuralos"\n    to: "neuralos"',
            ),
            (
                '  - "!resources/devtools/**" # dev-only extensions are loaded from source in development\n'
                'asarUnpack:',
                '  - "!resources/devtools/**" # dev-only extensions are loaded from source in development\n'
                '  - "!resources/neuralos/**" # shipped via extraResources only\n'
                'asarUnpack:',
            ),
            (
                'asarUnpack:\n  - resources/**\n  - "!resources/devtools/**"',
                'asarUnpack:\n  - resources/**\n  - "!resources/devtools/**"\n  - "!resources/neuralos/**"',
            ),
        ],
    )

    # 5. settings label + 6. en-US description
    patch_file(
        "src/renderer/i18n/label.ts",
        [(
            "[BuiltinMcpServerNames.hub]: 'settings.mcp.builtinServersDescriptions.hub'",
            "[BuiltinMcpServerNames.hub]: 'settings.mcp.builtinServersDescriptions.hub',\n"
            "  [BuiltinMcpServerNames.neuralos]: 'settings.mcp.builtinServersDescriptions.neuralos'",
        )],
    )
    patch_file(
        "src/renderer/i18n/locales/en-us.json",
        # insert at the SORTED slot (memory < neuralos < no) — i18n:check
        # rejects unsorted keys and the first cut anchored before "browser".
        [(
            '"settings.mcp.builtinServersDescriptions.no":',
            '"settings.mcp.builtinServersDescriptions.neuralos": "neuralOS instances — on-device data '
            'agents over verified probe menus. Ask plain-English questions about a data source; the '
            'local engine picks the probe and the instance bridge executes it. Configure the instances '
            'directory via NEURALOS_INSTANCES_DIR.",\n'
            '  "settings.mcp.builtinServersDescriptions.no":',
        )],
    )
    patch_file(
        "src/renderer/i18n/locales/zh-cn.json",
        # same sorted slot (memory < neuralos < no); keeps zh-CN key-complete
        # against the en-US-derived i18n type. English value — see note above.
        [(
            '"settings.mcp.builtinServersDescriptions.no":',
            '"settings.mcp.builtinServersDescriptions.neuralos": "neuralOS instances — on-device data '
            'agents over verified probe menus. Ask plain-English questions about a data source; the '
            'local engine picks the probe and the instance bridge executes it. Configure the instances '
            'directory via NEURALOS_INSTANCES_DIR.",\n'
            '  "settings.mcp.builtinServersDescriptions.no":',
        )],
    )

    if patches:
        changed_files.extend(patches)

    # Tripwire: a missed anchor above degrades silently into "activation
    # errors at runtime" (that is how ERA_NEGOTIATION_FAILED shipped), and
    # the typecheck gate cannot see it. Fail the sync loudly instead.
    verifications = [
        (
            "src/main/ai/mcp/servers/factory.ts",
            "case BuiltinMcpServerNames.neuralos:",
            "factory switch has no neuralos case — activation would fall through to the external path",
        ),
        (
            "src/main/ai/mcp/servers/factory.ts",
            "BuiltinMcpServerNames.neuralos\n  ].some((builtin) => builtin === name)",
            "factory in-memory allowlist has no neuralos entry",
        ),
        (
            "src/main/ai/mcp/servers/neuralos/NeuralosServer.ts",
            "import { McpServer } from '@modelcontextprotocol/server'",
            "NeuralosServer is not on the modern protocol generation — pinned-era negotiation would fail",
        ),
        (
            "src/shared/data/presets/mcpServers.ts",
            "name: BuiltinMcpServerNames.neuralos",
            "settings catalog has no neuralos preset",
        ),
        (
            "src/shared/ai/tools/cherryToolIdentity.ts",
            "NEURALOS: 'neuralos'",
            "the Cherry MCP server list has no neuralos entry",
        ),
        (
            "src/main/ai/toolApproval/builtinToolPolicyRegistry.ts",
            "neuralos_factory",
            "builtin tool policies have no neuralos_factory entry",
        ),
    ]
    failures = []
    for rel, needle, problem in verifications:
        fp = os.path.join(ROOT, rel)
        content = ""
        if os.path.exists(fp):
            with open(fp, "r", encoding="utf-8") as f:
                content = f.read()
        if needle not in content:
            failures.append(f"{rel}: {problem}")
    if failures:
        print("[neuralos-gate] FAILED — the sync tree would ship a broken neuralOS integration:")
        for failure in failures:
            print("  - " + failure)
        sys.exit(1)
    print("[neuralos-gate] ok — factory, modern-era server, preset and tool policies all wired")


def main():
    print(f"[rebrand] root = {ROOT}")
    handle_chinese_locales()
    delete_zh_docs()
    walk_and_rebrand()
    edit_package_json()
    edit_electron_builder_release_notes()
    trim_electron_languages()
    trim_language_picker()
    trim_i18next_config()
    fix_distinct_exe_test()
    apply_superagent_patches()
    apply_neuralos_integration()
    print(f"[rebrand] modified {len(changed_files)} files / operations")
    # summary log (first 200)
    for c in changed_files[:200]:
        print("  - " + c)
    if len(changed_files) > 200:
        print(f"  ... and {len(changed_files) - 200} more")
    print("[rebrand] done.")


if __name__ == "__main__":
    main()
