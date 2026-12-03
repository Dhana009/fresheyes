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
 * The hub-client region below is copied from plugboard at d7b7f19 (MIT; plugboard is built on claude-mods by
 * Plagemes); never edit it here. Its copyright lines:
 *   Copyright (c) 2026 Plagemes (claude-mods, the original work)
 *   Copyright (c) 2026 Dhana009 (plugboard changes and additions)
 */
import type { EngineInterface, Register } from 'claude-code'

const MOD = 'fresheyes'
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

/** The file the controller appends notices to. */
async function noticesFile($: EngineInterface): Promise<string> {
  return `${(await $.env.get('HOME')) ?? '~'}/.claude/fresheyes/notices.jsonl`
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
    since = new Date(await $.clock.now()).toISOString()
    return
  }
  for (const notice of await readNotices($)) {
    const id = typeof notice.id === 'string' ? notice.id : undefined
    const time = typeof notice.time === 'string' ? notice.time : ''
    if (id === undefined || sent.has(id) || time < since) continue
    sent.add(id)
    await hubNotify($, {
      level: notice.level === 'info' ? 'info' : 'warning',
      title: String(notice.title ?? 'fresheyes').slice(0, TITLE_MAX),
      body: String(notice.body ?? '').slice(0, BODY_MAX),
    })
  }
}

export const register: Register = (on) => {
  on('session.start', async ($, e, next) => {
    since = new Date(await $.clock.now()).toISOString()
    afterStart($, MOD, async () => hubHello($, { version: await pluginVersion($) }))
    return next(e)
  })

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