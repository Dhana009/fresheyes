/**
 * v0.2 phase 4: the fresheyes tab in plugboard's panel, with a stand-in hub (tests/hub.ts, plugboard's
 * shared/testing/hub.ts at 13e3689) and a stand-in log, and fresheyes without plugboard.
 * Run: claude plugin test .
 */
import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

import { fakeHub } from './hub'

const HOME = '/home/tester'
const NOW = Date.parse('2026-12-03T10:00:00Z')
// The panel is the hub's pane. The live engine sets `e.plugin` to mods-hub there; this kit does not set it, so the
// empty tab under the real hub (a matcher without `plugin`) shows only in claude plugin validate (test_hub_v2.py).
const PANEL = {
  plugin: 'mods-hub',
  component: 'Pane',
  requestId: 'claude-mods',
  props: {
    title: 'Claude Mods',
    isFocused: false,
    bodyColumns: 100,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 40 },
    view: {},
  },
} as const

const END = {
  event: 'cycle_end', project: '/p', id: 'w-1a2b3c4d', cycle: 1, kind: 'any', level: 'strong', level_by: 'agent',
  state: 'passed', ended_by: 'round_2', waits: [], after_ask: true, processes: 9, seconds: 184, cost_usd: 0.61,
}
const LOG = [
  { at: '2026-12-01T09:00:00Z', event: 'ask', words: ['review'] },
  { at: '2026-12-01T09:05:00Z', ...END },
  { at: '2026-12-02T09:05:00Z', ...END, id: 'backup', level: 'light', level_by: 'rule', ended_by: 'person', state: 'closed_unresolved', cost_usd: null, waits: ['round_cap'] },
].map(line => JSON.stringify(line)).join('\n')
// A review three months back: still among the latest 20, never in this week's totals.
const OLD = JSON.stringify({ at: '2026-09-10T09:00:00Z', ...END, id: 'old-plan', level: 'medium', level_by: 'default', ended_by: 'round_1' })
// The weekly report's notice, written by the SessionStart hook 20 s before the module started.
const NOTICES = JSON.stringify({ id: 'r1', time: '2026-12-03T09:59:40+00:00', level: 'info', title: 'fresheyes weekly report ready', body: '/r.md' })

/** The machine the module sees: a home folder with one month of log and one report. */
function standIn(on: On): void {
  on('env.get', (_$, e) => ({ value: e.name === 'HOME' ? HOME : undefined }))
  on('clock.now', () => ({ value: NOW }))
  on('fs.read', (_$, e) => {
    if (e.path.endsWith('plugin.json')) return { value: '{"version": "0.2.0"}' }
    if (e.path === `${HOME}/.claude/fresheyes/log-2026-12.jsonl`) return { value: LOG }
    if (e.path === `${HOME}/.claude/fresheyes/log-2026-09.jsonl`) return { value: OLD }
    if (e.path === `${HOME}/.claude/fresheyes/notices.jsonl`) return { value: NOTICES }
    throw new Error(`no such file: ${e.path}`)
  })
  on('fs.list', (_$, e) => {
    if (e.path !== `${HOME}/.claude/fresheyes/reports`) throw new Error('no such folder')
    return { value: [{ name: '2026-11-26.md', kind: 'file', isLink: false, size: 1, mtimeMs: 0 }, { name: '2026-12-03.md', kind: 'file', isLink: false, size: 1, mtimeMs: 0 }] }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
}

test('the tab lists the latest reviews and the week from the log, with plugboard', async ($, on) => {
  const hub = fakeHub(on)
  standIn(on)
  await $.session.start({ cwd: '/p', surface: 'terminal', isInteractive: true })
  hub.tab = 'fresheyes'
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANEL, surface })
    expect((await ui.find({ type: 'Text', text: /^backup ·/ }))?.text).toBe('backup · light (rule) · person · cost unknown')
    expect((await ui.find({ type: 'Text', text: /^w-1a2b3c4d/ }))?.text).toBe('w-1a2b3c4d · strong (agent) · round_2 · $0.61')
    expect((await ui.find({ type: 'Text', text: /^old-plan/ }))?.text).toBe('old-plan · medium (default) · round_1 · $0.61')
    expect((await ui.find({ type: 'Text', text: /^asks/ }))?.text).toBe('asks 1, passed 0 · reviews 2, after an ask 2')
    expect((await ui.find({ type: 'Text', text: /^passed/ }))?.text).toBe('passed 1 · sent to the person 1 · closed 1')
    expect((await ui.find({ type: 'Text', text: /^Report:/ }))?.text).toBe(`Report: ${HOME}/.claude/fresheyes/reports/2026-12-03.md`)
    await ui.unmount()
  }
  expect(hub.tabs.map(tab => [tab.id, tab.title])).toEqual([['fresheyes', 'fresheyes']])
})

test('the weekly notice written as the session starts is sent', async ($, on) => {
  const hub = fakeHub(on)
  standIn(on)
  on('turn.complete', () => ({ text: '' }))
  await $.session.start({ cwd: '/p', surface: 'terminal', isInteractive: true })
  await $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' } as never)
  expect(hub.notified.map(one => [one.level, one.title])).toEqual([['info', 'fresheyes weekly report ready']])
})

test('another tab of the panel is left to the hub', async ($, on) => {
  const hub = fakeHub(on)
  standIn(on)
  await $.session.start({ cwd: '/p', surface: 'terminal', isInteractive: true })
  hub.tab = 'home'
  const ui = await $.ui.mount({ ...PANEL, surface: 'terminal' })
  expect(await ui.find({ type: 'Text', text: /Latest reviews/ })).toBeUndefined()
  await ui.unmount()
})

test('fresheyes works without plugboard: it starts and draws nothing of its own', async ($, on) => {
  standIn(on)
  await $.session.start({ cwd: '/p', surface: 'terminal', isInteractive: true })
  const ui = await $.ui.mount({ ...PANEL, surface: 'terminal' })
  expect(await ui.find({ type: 'Text', text: /Latest reviews/ })).toBeUndefined()
  await ui.unmount()
})
