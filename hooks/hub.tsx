/**
 * fresheyes' link to plugboard's hub (mods-hub): https://github.com/Dhana009/plugboard (docs/PLUG_IN.md).
 *
 * fresheyes is Python; this module does only the hub's part (spec.md, "On the hub"). In session.start it says hello,
 * so the hub shows every plugin.json userConfig field on its Home. When a turn completes, it sends each new line of
 * ~/.claude/fresheyes/notices.jsonl to the hub at its level, info or warning (a toast without the hub). The controller writes one line
 * for each move into waiting_for_person and each pass with warnings, whichever path ran review: the turn in which the
 * author ran fresheyes itself, and the turn the automatic review's wake starts, both complete, so this one event covers
 * both. Each notice is sent once (by its id), and only notices written since this module started.
 *
 * With plugboard, it also registers a fresheyes tab (v0.2 spec part 6) and draws it in the hub's panel: the latest 20
 * finished reviews from the log (~/.claude/fresheyes/log-<YYYY-MM>.jsonl: id, level, who set it, how it ended,
 * cost) and this week's totals, with the newest weekly report's path. It re-reads the log when the tab opens and after
 * each notice. Without plugboard the tab is not there, and `fresheyes status --stats` prints the same numbers.
 *
 * shared/render-safe.ts is plugboard's, copied at 13e3689 (the hub-client region below is unchanged there).
 *
 * The hub-client region below is copied from plugboard at d7b7f19 (MIT; plugboard is built on claude-mods by
 * Plagemes); never edit it here. Its copyright lines:
 *   Copyright (c) 2026 Plagemes (claude-mods, the original work)
 *   Copyright (c) 2026 Dhana009 (plugboard changes and additions)
 */
import type { EngineInterface, Register } from 'claude-code'

import { hubTabBelow, paneFailure } from './shared/render-safe'

const MOD = 'fresheyes'
const TAB = 'fresheyes'
const PANEL = 'claude-mods'
const LATEST = 20
const WEEK_MS = 7 * 24 * 60 * 60 * 1000
const MONTHS_BACK = 12
// A notice written this long before the module started still counts: the SessionStart hook writes the weekly
// report's notice at about the time the module starts.
const NOTICE_GRACE_MS = 60_000
const TITLE_MAX = 200
const BODY_MAX = 2000
const sent = new Set<string>()
let since = ''

interface Notice {
  id?: unknown
  time?: unknown
  level?: unknown
  title?: unknown
  body?: unknown
}

/** One finished review, as its cycle_end line in the log has it. */
interface CycleEnd {
  at: string
  id: string
  cycle: number
  level: string
  levelBy: string
  endedBy: string
  state: string
  cost: number | null
  afterAsk: boolean
  waited: boolean
  processes: number
  seconds: number
}

/** This week's totals (spec part 5, item 1). */
interface Totals {
  asks: number
  asksPassed: number
  reviews: number
  afterAsk: number
  passed: number
  sentToPerson: number
  closed: number
  processes: number
  cost: number
  seconds: number
}

/** What the tab draws. */
interface TabData {
  latest: CycleEnd[]
  week: Totals
  report: string | undefined
}

let tabData: TabData | undefined
let isStale = true
let wasShown = false

/** fresheyes' folder in the home folder. */
async function userDir($: EngineInterface): Promise<string> {
  return `${(await $.env.get('HOME')) ?? '~'}/.claude/fresheyes`
}

/** The file the controller appends notices to. */
async function noticesFile($: EngineInterface): Promise<string> {
  return `${await userDir($)}/notices.jsonl`
}

/** Every JSON object line of a file; none when it is missing or unreadable. */
async function readLines($: EngineInterface, path: string): Promise<Record<string, unknown>[]> {
  let text = ''
  try {
    text = await $.fs.read(path)
  } catch {
    return []
  }
  const found: Record<string, unknown>[] = []
  for (const line of text.split('\n')) {
    if (line.trim() === '') continue
    try {
      const parsed = JSON.parse(line) as unknown
      if (typeof parsed === 'object' && parsed !== null && !Array.isArray(parsed)) found.push(parsed as Record<string, unknown>)
    } catch {
      // A broken line is skipped.
    }
  }
  return found
}

/** The log's month file names, this month first and back MONTHS_BACK months. */
function logMonths(now: number): string[] {
  const day = new Date(now)
  const months: string[] = []
  for (let back = 0; back < MONTHS_BACK; back += 1) {
    const month = new Date(Date.UTC(day.getUTCFullYear(), day.getUTCMonth() - back, 1))
    months.push(`${month.getUTCFullYear()}-${String(month.getUTCMonth() + 1).padStart(2, '0')}`)
  }
  return months
}

/** The month a time falls in, as the log's file names spell it. */
function monthOf(at: number): string {
  const day = new Date(at)
  return `${day.getUTCFullYear()}-${String(day.getUTCMonth() + 1).padStart(2, '0')}`
}

/** A cycle_end line as the tab shows it. */
function cycleEnd(line: Record<string, unknown>): CycleEnd {
  const text = (value: unknown): string => (typeof value === 'string' ? value : '')
  const count = (value: unknown): number => (typeof value === 'number' ? value : 0)
  return {
    at: text(line.at),
    id: text(line.id),
    cycle: count(line.cycle),
    level: text(line.level),
    levelBy: text(line.level_by),
    endedBy: text(line.ended_by),
    state: text(line.state),
    cost: typeof line.cost_usd === 'number' ? line.cost_usd : null,
    afterAsk: line.after_ask === true,
    waited: Array.isArray(line.waits) && line.waits.length > 0,
    processes: count(line.processes),
    seconds: count(line.seconds),
  }
}

/** This week's totals from the log's lines. */
function weekTotals(lines: Record<string, unknown>[], ends: CycleEnd[]): Totals {
  const events = (name: string): number => lines.filter(line => line.event === name).length
  return {
    asks: events('ask'),
    asksPassed: events('ask_passed') + events('ask_declined'),
    reviews: ends.length,
    afterAsk: ends.filter(end => end.afterAsk).length,
    passed: ends.filter(end => end.state === 'passed').length,
    sentToPerson: ends.filter(end => end.waited).length,
    closed: ends.filter(end => end.state === 'closed_unresolved').length,
    processes: ends.reduce((sum, end) => sum + end.processes, 0),
    cost: ends.reduce((sum, end) => sum + (end.cost ?? 0), 0),
    seconds: ends.reduce((sum, end) => sum + end.seconds, 0),
  }
}

/** The newest weekly report's path, or undefined. */
async function newestReport($: EngineInterface): Promise<string | undefined> {
  const folder = `${await userDir($)}/reports`
  try {
    const names = (await $.fs.list(folder)).map(entry => entry.name).filter(name => name.endsWith('.md')).sort()
    const last = names[names.length - 1]
    return last === undefined ? undefined : `${folder}/${last}`
  } catch {
    return undefined
  }
}

/** Reads what the tab draws from the log and the reports folder. */
async function loadTab($: EngineInterface): Promise<TabData> {
  const now = await $.clock.now()
  const dir = await userDir($)
  const since = new Date(now - WEEK_MS).toISOString().slice(0, 19)
  const weekStart = monthOf(now - WEEK_MS)
  let lines: Record<string, unknown>[] = []
  for (const month of logMonths(now)) {
    // Back month by month: the week's months always, then on until LATEST reviews are found.
    if (month < weekStart && lines.filter(line => line.event === 'cycle_end').length >= LATEST) break
    lines = [...(await readLines($, `${dir}/log-${month}.jsonl`)), ...lines]
  }
  const ends = lines.filter(line => line.event === 'cycle_end').map(cycleEnd)
  const weekLines = lines.filter(line => typeof line.at === 'string' && line.at.slice(0, 19) >= since)
  const weekEnds = ends.filter(end => end.at.slice(0, 19) >= since)
  return { latest: ends.slice(-LATEST).reverse(), week: weekTotals(weekLines, weekEnds), report: await newestReport($) }
}

/** The line the tab shows for one finished review. */
function reviewLine(end: CycleEnd): string {
  const cost = end.cost === null ? 'cost unknown' : `$${end.cost.toFixed(2)}`
  return `${end.id} · ${end.level} (${end.levelBy}) · ${end.endedBy || end.state} · ${cost}`
}

/** The lines of this week's totals. */
function weekLines(week: Totals): string[] {
  return [
    `asks ${week.asks}, passed ${week.asksPassed} · reviews ${week.reviews}, after an ask ${week.afterAsk}`,
    `passed ${week.passed} · sent to the person ${week.sentToPerson} · closed ${week.closed}`,
    `processes ${week.processes} · cost $${week.cost.toFixed(2)} · time ${week.seconds} s`,
  ]
}

/** The version in this plugin's plugin.json. */
async function pluginVersion($: EngineInterface): Promise<string> {
  const manifest = JSON.parse(await $.fs.read(`${$.plugin.root}/.claude-plugin/plugin.json`)) as { version?: unknown }
  return typeof manifest.version === 'string' ? manifest.version : 'unknown'
}

/** Every notice in the file; none when it is missing or unreadable. */
async function readNotices($: EngineInterface): Promise<Notice[]> {
  let text = ''
  try {
    text = await $.fs.read(await noticesFile($))
  } catch {
    return []
  }
  const found: Notice[] = []
  for (const line of text.split('\n')) {
    if (line.trim() === '') continue
    try {
      const parsed = JSON.parse(line) as unknown
      if (typeof parsed === 'object' && parsed !== null) found.push(parsed as Notice)
    } catch {
      // A broken line is skipped.
    }
  }
  return found
}

/** Sends each notice not sent yet and written since this module started. */
async function sendNotices($: EngineInterface): Promise<void> {
  if (since === '') {
    since = new Date((await $.clock.now()) - NOTICE_GRACE_MS).toISOString()
    return
  }
  for (const notice of await readNotices($)) {
    const id = typeof notice.id === 'string' ? notice.id : undefined
    const time = typeof notice.time === 'string' ? notice.time : ''
    if (id === undefined || sent.has(id) || time < since) continue
    sent.add(id)
    isStale = true
    await hubNotify($, {
      level: notice.level === 'info' ? 'info' : 'warning',
      title: String(notice.title ?? 'fresheyes').slice(0, TITLE_MAX),
      body: String(notice.body ?? '').slice(0, BODY_MAX),
    })
  }
}

export const register: Register = (on) => {
  on('session.start', async ($, e, next) => {
    since = new Date((await $.clock.now()) - NOTICE_GRACE_MS).toISOString()
    afterStart($, MOD, async () => hubHello($, { version: await pluginVersion($) }, { id: TAB, title: 'fresheyes', order: 60 }))
    return next(e)
  })

  // `plugin: '*'`: the engine sets `e.plugin` to the pane's opener (mods-hub), and a matcher that leaves `plugin` out
  // hears only fresheyes' own panes, so the tab stayed empty. Only the hub can hold the claude-mods id.
  on('ui.render', { plugin: '*', component: 'Pane', requestId: PANEL }, async ($, e, next) => {
    if (!(await hubTabIs($, TAB))) {
      wasShown = false
      return next(e)
    }
    if (!wasShown || isStale || tabData === undefined) {
      tabData = await loadTab($)
      isStale = false
      wasShown = true
    }
    const data = tabData
    const { Box, Text } = $.ui.resolve(e)
    return (
      <Box flexDirection="column">
        {hubTabBelow(await next(e))}
        <Box key="fresheyes-tab" flexDirection="column">
          <Text bold>Latest reviews</Text>
          {data.latest.length === 0 && <Text dimColor>No finished reviews in the log yet.</Text>}
          {data.latest.map(end => (
            <Text key={`review-${end.id}-${end.cycle}`}>{reviewLine(end)}</Text>
          ))}
          <Text bold>This week</Text>
          {weekLines(data.week).map(line => (
            <Text>{line}</Text>
          ))}
          <Text dimColor>{data.report === undefined ? 'No weekly report yet.' : `Report: ${data.report}`}</Text>
        </Box>
      </Box>
    )
  }).catch(async ($, e, next) =>
    paneFailure($.ui.resolve(e), { title: MOD, failure: next.error, below: await next(e).catch(() => null), onRetry: () => $.ui.invalidate('ui.render') }))

  on('turn.complete', async ($, e, next) => {
    const done = await next(e)
    if (e.agentId !== undefined) return done
    await sendNotices($).catch(error =>
      $.ui.log(`${MOD}: notices: ${error instanceof Error ? error.message : String(error)}`, { to: 'debug' }))
    return done
  })
}

// #region @vendored shared/hub-client.ts (plugboard d7b7f19): edit the source in plugboard, not here.
// mods-hub client (docs/MOD_CONTRACT.md): uses the hub when it is installed, keeps working when it is not.

type HubMods = EngineInterface['mods']

/** Publishes an event on the hub's bus; false when there is no hub or it refused the event. */
async function hubPublish($: EngineInterface, input: Parameters<HubMods['publish']>[0]): Promise<boolean> {
  try {
    await $.mods.publish(input)
    return true
  } catch {
    return false
  }
}

/**
 * Routes a notification through the hub (channels, silent, night, presence), or shows it as a toast when there is
 * no hub: `title — body`, for `fallback.timeoutMs` when given (the toast's own option).
 */
async function hubNotify($: EngineInterface, input: Parameters<HubMods['notify']>[0], fallback: { timeoutMs?: number } = {}): Promise<void> {
  try {
    await $.mods.notify(input)
  } catch {
    const text = input.body === undefined || input.body === '' ? input.title : `${input.title} — ${input.body}`
    if (fallback.timeoutMs === undefined) $.ui.toast(text)
    else $.ui.toast(text, { timeoutMs: fallback.timeoutMs })
  }
}

/** The global mode (presence, silent, night, interaction), or undefined when there is no hub. */
async function hubMode($: EngineInterface): Promise<Awaited<ReturnType<HubMods['mode']>> | undefined> {
  try {
    return await $.mods.mode()
  } catch {
    return undefined
  }
}

/** Announces this mod to the hub, with its panel tab when it has one; call once from `session.start`. */
async function hubHello($: EngineInterface, hello: Parameters<HubMods['hello']>[0], tab?: Parameters<HubMods['registerTab']>[0]): Promise<boolean> {
  try {
    await $.mods.hello(hello)
    if (tab !== undefined) await $.mods.registerTab(tab)
    return true
  } catch {
    return false
  }
}

/** Opens the shared panel on this mod's tab; false when there is no hub (open your own pane then). */
async function hubShowTab($: EngineInterface, id: string): Promise<boolean> {
  try {
    return (await $.mods.showTab({ id })).isPlaced
  } catch {
    return false
  }
}

/**
 * Stops, pauses or resumes the automatic work (`control.stop` / `control.pause` / `control.resume`) in this session
 * or, with `scope: 'all'`, in every session; false when there is no hub (stop what you run yourself then).
 */
async function hubStop($: EngineInterface, input: Parameters<HubMods['stop']>[0]): Promise<boolean> {
  try {
    await $.mods.stop(input)
    return true
  } catch {
    return false
  }
}

/** Puts a fact on the hub's blackboard as `<this mod>.<name>`; false when there is no hub or it refused the fact. */
async function hubShareFact($: EngineInterface, input: Parameters<HubMods['share']>[0]): Promise<boolean> {
  try {
    await $.mods.share(input)
    return true
  } catch {
    return false
  }
}

/** A fact from the hub's blackboard by its full key (`stack-detector.stack`); undefined when there is no hub or no such fact. */
async function hubReadFact($: EngineInterface, key: string): Promise<Awaited<ReturnType<HubMods['read']>> | undefined> {
  try {
    return (await $.mods.read({ key })) ?? undefined
  } catch {
    return undefined
  }
}

/** Whether the shared panel shows tab `id` now; read while drawing, it subscribes the drawing. */
async function hubTabIs($: EngineInterface, id: string): Promise<boolean> {
  const { value } = await $.state.get({ plugin: 'mods-hub', key: 'tab' })
  return value === id
}
/**
 * Runs a mod's start-up work (the hub hello, a first scan, loading what it keeps) once `session.start` has returned,
 * after a short delay staggered by the mod's name (0.15–1.35 s), so ~200 mods sharing one hooks worker do not all wait
 * on the hub, a process or the disk inside the session.start chain (`ran past its 10s budget`). A failure is logged
 * to the debug log. Call it from `session.start` in place of `await work()`; never await the hub there
 * (scripts/check-startup.mjs).
 */
function afterStart($: EngineInterface, mod: string, work: () => Promise<unknown>): void {
  let hash = 7
  for (let i = 0; i < mod.length; i += 1) hash = (hash * 31 + mod.charCodeAt(i)) % 1_200
  $.clock.after(150 + hash, () => {
    void work().catch(error => $.ui.log(`${mod}: start-up work failed: ${error instanceof Error ? error.message : String(error)}`, { to: 'debug' }))
  })
}
// #endregion @vendored shared/hub-client.ts