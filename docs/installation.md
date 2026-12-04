# Installation and host verification

The release ZIP contains an `ascent/` folder with the license. Extract it directly under the provider's project skills directory. For a source checkout, the commands below copy the same skill and include its MIT license. Choose one provider installation at a time. Check for an existing `ascent` folder before copying.

### macOS and Linux

```sh
project=/path/to/your/repository
skills_dir="$project/.agents/skills"   # Codex
# skills_dir="$project/.claude/skills" # Claude Code
mkdir -p "$skills_dir"
test ! -e "$skills_dir/ascent" && cp -R skills/ascent "$skills_dir/ascent" && cp LICENSE "$skills_dir/ascent/LICENSE"
```

### Windows PowerShell

```powershell
$projectDir = 'D:\projects\your-repository'
$skillDir = Join-Path $projectDir '.agents/skills' # Claude Code uses .claude/skills
$destination = Join-Path $skillDir 'ascent'
if (Test-Path -LiteralPath $destination) { throw 'ascent is already installed here' }
New-Item -ItemType Directory -Force -Path $skillDir | Out-Null
Copy-Item -LiteralPath 'skills/ascent' -Destination $destination -Recurse
Copy-Item -LiteralPath 'LICENSE' -Destination (Join-Path $destination 'LICENSE')
```

Open a new agent session in the target project. In Codex, use its skill selector or mention `$ascent`. In Claude Code, use `/ascent`. Ask it to identify the loaded SKILL.md and the mandatory condition for promotion. Then try a narrowly scoped comparison with a supplied gate. Check the actual response before recording compatibility. The standard format also permits manual loading by referring directly to the file on other agents. [Codex documentation](https://developers.openai.com/codex/skills) · [Claude Code documentation](https://code.claude.com/docs/en/skills) · [Agent Skills specification](https://agentskills.io/specification)

### T3 Code

1. Install into the target project for the provider you selected. When using a worktree, ensure the skill is available in that checkout. A worktree created from a commit may omit local uncommitted copies.
2. Open a new thread in that project, select Codex or Claude, and invoke the skill using that provider's spelling. If the composer treats the text as a T3 command, request “Use the ASCENT skill at the project skill path to investigate …” and give the relative SKILL.md path.
3. Confirm the provider located the local package. Ask for the actual project path, first evidence step and applicable gate. Keep the T3 provider name, model, version, invocation and observed result in your compatibility record.
4. For multi-agent work, select a committed base and verify child permissions separately. The coordinator owns reservations, deadlines, handoffs and outstanding work.

**Observed on Windows for this release.** In a fresh T3 Codex session, the repo-local package appeared in the startup skill catalog and a request using `$ascent` resolved to `.agents/skills/ascent/SKILL.md`. A fresh T3 Claude session recognized `/ascent` and reported loading `.claude/skills/ascent/SKILL.md`. Both identified the linked constitution and mandatory promotion rule. The coordinator compared the installed files and removed both test installations. This checks project-local invocation on the tested providers. Interactive composer behavior in other T3 versions and discovery in other agent hosts remain unverified.

To update, review the new release, move the installed `ascent` folder to a backup outside the host's skill discovery directories, copy the new whole folder and open a fresh session. Verify that an old file is absent and the desired version loads. To uninstall, remove just the installed `ascent` folder and reopen the session. Retain research run directories according to your project's retention agreement.
