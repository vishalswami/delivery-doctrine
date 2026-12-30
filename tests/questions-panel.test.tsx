import { describe, expect, mock, test } from 'claude-code/testing'

const PATH = '/repo/.delivery-doctrine/questions-s1.md'
const QUESTION = '## Merge S3 before S4?\na. yes (recommended)\nb. no'
const many = (n: number) => Array.from({ length: n }, (_, i) => `## Question ${i + 1}?\ndetail`).join('\n\n')
const FULL = '## Ship it?\n*From: S1 implementer, PR #1*\n\n**What this is:** a thing.\n\n- **a.** yes\n- **b.** no\n\n**Recommended: a**, since it is tested.'
const QUEUE = 'Next free: 9\n\n## 7 · Merge S3 first?\ndetail\n\n## 8 · Ship?\nmore\n\n## Closed\n- 6 · Old? -> yes'
const mountPanel = ($: any, viewport: any) => $.ui.mount({ plugin: 'delivery-doctrine', component: 'Pane', surface: 'terminal', requestId: 'open-questions', viewport, props: PANE })
const BAND = { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 20, bodyColumns: 80, scroll: { offset: 0, bodyRows: 20 }, view: {} }
const PANE = { title: 'Waiting on you', isFocused: false, bodyColumns: 60, placement: 'dock', scroll: { offset: 0, bodyRows: 30 }, view: {} }

async function begin($: any, on: any, files: Record<string, string>, { isFullscreen = false, hasSurvey = false, isOff = false, version = '2.1.337', gitDir = '/repo/.git', isDropped = false, isBehind = false, isUnplaced = false, answer = { result: { stdout: '7 added. Next free: 8' }, text: '7 added. Next free: 8' } as any } = {}) {
  const clock = mock.clock(on)
  const panes = new Set<string>()
  const widths: number[] = []
  const focused: boolean[] = []
  on('command.register', (_: any, e: any) => ({ value: { command: e.name } }))
  on('command.run', () => ({ text: '' }))
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('env.get', (_: any, e: any) => ({ value: isOff && e.name === 'DOCTRINE_QUESTIONS' ? '0' : undefined }))
  on('session.version', () => ({ value: { version } }))
  on('session.id', () => ({ value: 's1' }))
  on('session.cwd', () => ({ value: '/repo/tree' }))
  on('process.run', () => ({ value: { exitCode: 0, stdout: `${gitDir}\n`, stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }))
  on('prompt.submit', (_: any, e: any) => (isDropped ? { drop: 'blocked' } : { text: e.text }))
  on('turn.complete', () => ({ text: '' }))
  on('ui.open', (_: any, e: any) => { panes.add(e.id); widths.push(e.columns); focused.push(e.focus === true); return { value: { isPlaced: true } } })
  on('ui.close', (_: any, e: any) => { panes.delete(e.id); return { value: undefined } })
  on('ui.panes', () => ({ value: [...panes].map(id => ({ id, title: id, isShown: !isBehind, isFocused: false, isPlaced: !isUnplaced })) }))
  on('fs.read', (_: any, e: any) => {
    if (!(e.path in files)) throw new Error('ENOENT')
    return { value: files[e.path] }
  })
  on('tool.call', () => answer)
  on('ui.render', ($: any, e: any) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine</Text>
  })
  const viewport = { columns: 200, rows: 50, isFullscreen }
  await $.session.start({ cwd: '/repo/tree', surface: 'terminal', isInteractive: true })
  const band = await $.ui.mount({ plugin: 'delivery-doctrine', component: 'AbovePrompt', surface: 'terminal', requestId: 'above-prompt', viewport, props: { ...BAND, hasSurvey } })
  await clock.advance(4000)
  const lines = async (ui: any) => (await ui.findAll({ type: 'Text' })).map((t: any) => t.text).filter((text: string) => text !== 'engine')
  return { clock, band, panes, widths, focused, lines, viewport }
}

const reply = ($: any, kind: string) => $.prompt.submit({ text: 'a', origin: { kind }, wait: false })
const ask = ($: any, command = 'doctrine-question add "Ship?"', more = {}) => $.tool.call({ tool: 'Bash', command, ...more })
const finish = ($: any, agentId?: string) => $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't', reason: 'answer', ...(agentId ? { agentId } : {}) })

describe('the band', () => {
  test('given an open question when it draws then it shows the heading and not the detail', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION })

    expect(await lines(band)).toEqual(['Waiting on you (1)', '1. Merge S3 before S4?'])
    await band.unmount()
  })

  test('given eight questions when it draws then it stays at seven rows', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: many(8) })

    const shown = await lines(band)

    expect(shown.length).toBe(7)
    expect(shown[6]).toBe('+3 more')
    await band.unmount()
  })

  test('given no file when it draws then nothing of it shows', async ($, on) => {
    const { band, lines } = await begin($, on, {})

    expect(await lines(band)).toEqual([])
    await band.unmount()
  })

  test('given questions switched off when one is open then neither band nor panel shows', async ($, on) => {
    const { band, lines, panes } = await begin($, on, { [PATH]: QUESTION }, { isFullscreen: true, isOff: true })

    expect(await lines(band)).toEqual([])
    expect(panes.size).toBe(0)
    await band.unmount()
  })

  test('given a version that cannot draw the panel when a question is open then nothing shows', async ($, on) => {
    const { band, lines, panes } = await begin($, on, { [PATH]: QUESTION }, { isFullscreen: true, version: '2.1.336' })

    expect(await lines(band)).toEqual([])
    expect(panes.size).toBe(0)
    await band.unmount()
  })

  test('given a git that answers with a relative path when a question is open then it is found', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION }, { gitDir: '../.git' })

    expect((await lines(band)).length).toBe(2)
    await band.unmount()
  })

  test('given a reply that a hook drops when it is sent then the question stays', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION }, { isDropped: true })

    await reply($, 'composer')

    expect((await lines(band)).length).toBe(2)
    await band.unmount()
  })

  test('given numbered questions when the band draws then its title names the next free number', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUEUE })

    expect(await lines(band)).toEqual(['Waiting on you (2) · Next free: 9', '7 · Merge S3 first?', '8 · Ship?'])
    await band.unmount()
  })

  test('given the band when its button is pressed then the panel opens with the keyboard', async ($, on) => {
    const { band, panes, focused } = await begin($, on, { [PATH]: QUEUE })

    await band.press({ key: 'open' })

    expect(panes.size).toBe(1)
    expect(focused.at(-1)).toBe(true)
    await band.unmount()
  })

  test('given a queue written with a Q when the band draws then it still shows', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: 'Next free: Q9\n\n## Q8 · Ship?\nmore' })

    expect(await lines(band)).toEqual(['Waiting on you (1) · Next free: Q9', 'Q8 · Ship?'])
    await band.unmount()
  })

  test('given a preamble and a heading inside a code block when it draws then only the real question counts', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: 'intro\n\n## First?\n```\n## not one\n```\nend' })

    expect(await lines(band)).toEqual(['Waiting on you (1)', '1. First?'])
    await band.unmount()
  })

  test('given nothing open when numbering has started then the band still names the next free number', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: 'Next free: 9\n\n## Closed\n- 8 · Ship? -> yes\n' })

    expect(await lines(band)).toEqual(['Nothing open · Next free: 9'])
    await band.unmount()
  })

  test('given the panel is shown when the band draws then it is one line with the open numbers and the next free one', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true })

    expect(await lines(band)).toEqual(['Open: 7, 8 · Next free: 9'])
    await band.unmount()
  })

  test('given a reply when the lead has not read it yet then the band keeps the next free number', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUEUE })

    await reply($, 'composer')

    expect(await lines(band)).toEqual(['Next free: 9'])
    await band.unmount()
  })

  test('given another row above the prompt when the band draws then that row stays', async ($, on) => {
    const { band } = await begin($, on, { [PATH]: QUEUE })

    expect((await band.findAll({ type: 'Text' })).map((t: any) => t.text)).toContain('engine')
    await band.unmount()
  })

  test('given a survey when it draws then it yields', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION }, { hasSurvey: true })

    expect(await lines(band)).toEqual([])
    await band.unmount()
  })

  test('given an open question when the user replies then it hides at once', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION })

    await reply($, 'composer')

    expect(await lines(band)).toEqual([])
    await band.unmount()
  })

  test('given an open question when a subagent reports then it stays', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION })

    await reply($, 'task-notification')

    expect((await lines(band)).length).toBe(2)
    await band.unmount()
  })

  test('given a reply when the turn ends with the question still open then it returns', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION })
    await reply($, 'composer')

    await finish($)

    expect((await lines(band)).length).toBe(2)
    await band.unmount()
  })

  test('given a reply when only a subagent turn ends then it stays hidden', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUESTION })
    await reply($, 'composer')

    await finish($, 'agent-1')

    expect(await lines(band)).toEqual([])
    await band.unmount()
  })

  test('given a reply when the lead cleared the file then nothing returns at the turn end', async ($, on) => {
    const files = { [PATH]: QUESTION }
    const { band, lines } = await begin($, on, files)
    await reply($, 'composer')

    files[PATH] = ''
    await finish($)

    expect(await lines(band)).toEqual([])
    await band.unmount()
  })
})

describe('the panel', () => {
  test('given fullscreen when a question opens then the panel shows it whole and the band gives way', async ($, on) => {
    const { band, lines, panes, viewport } = await begin($, on, { [PATH]: QUESTION }, { isFullscreen: true })

    const pane = await $.ui.mount({ plugin: 'delivery-doctrine', component: 'Pane', surface: 'terminal', requestId: 'open-questions', viewport, props: PANE } as any)

    expect([...panes]).toEqual(['open-questions'])
    expect((await pane.find({ type: 'Markdown' }))?.props.text).toBe('a. yes (recommended)\nb. no')
    expect(await lines(band)).toEqual([])
    await pane.unmount()
    await band.unmount()
  })

  test('given fullscreen when the panel opens then it asks for 64 columns', async ($, on) => {
    const { band, widths } = await begin($, on, { [PATH]: QUESTION }, { isFullscreen: true })

    expect(widths).toEqual([64])
    await band.unmount()
  })

  test('given a full question when the panel draws then number, source and recommendation each have their style', async ($, on) => {
    const { band, viewport } = await begin($, on, { [PATH]: FULL }, { isFullscreen: true })

    const pane = await mountPanel($, viewport)

    const heading = await pane.find({ type: 'Text', text: /^1\. Ship it\?$/ })
    const from = await pane.find({ type: 'Text', text: /^From: S1/ })
    const pick = await pane.find({ type: 'Text', text: /^Recommended: a$/ })
    expect([heading?.props.bold, heading?.props.color]).toEqual([true, 'suggestion'])
    expect([from?.props.italic, from?.props.color]).toEqual([true, 'inactive'])
    expect([pick?.props.bold, pick?.props.color]).toEqual([true, 'success'])
    expect((await pane.find({ type: 'Text', text: /since it is tested/ }))?.text).toBe('Recommended: a, since it is tested.')
    expect((await pane.find({ type: 'Markdown' }))?.props.text).toBe('**What this is:** a thing.\n\n- **a.** yes\n- **b.** no')
    await pane.unmount()
    await band.unmount()
  })

  test('given nine questions when the panel draws then the list stays put with eight and the rest scrolls', async ($, on) => {
    const { band, viewport } = await begin($, on, { [PATH]: many(9) }, { isFullscreen: true })

    const pane = await mountPanel($, viewport)

    const listed = (await pane.findAll({ type: 'Button' })).map((button: any) => button.key).filter((key: string) => key.startsWith('go-'))
    const scrolling = (await pane.findAll({ type: 'Box' })).filter((box: any) => box.props.overflowY === 'scroll')
    expect(listed.length).toBe(8)
    expect((await pane.find({ type: 'Text', text: /^\+1 more below$/ }))?.text).toBe('+1 more below')
    expect(scrolling.length).toBe(1)
    expect((await pane.findAll({ type: 'Markdown' })).length).toBe(9)
    await pane.unmount()
    await band.unmount()
  })

  test('given an open panel when close is pressed then it closes', async ($, on) => {
    const { band, panes, viewport } = await begin($, on, { [PATH]: QUESTION }, { isFullscreen: true })
    const pane = await mountPanel($, viewport)

    await pane.press({ key: 'close' })

    expect(panes.size).toBe(0)
    await pane.unmount()
    await band.unmount()
  })

  test('given an open panel when the user runs the command then the panel takes the keyboard', async ($, on) => {
    const { band, panes, focused } = await begin($, on, { [PATH]: QUESTION }, { isFullscreen: true })

    await $.command.run({ command: 'questions', args: '' } as any)

    expect(panes.size).toBe(1)
    expect(focused).toEqual([false, true])
    await band.unmount()
  })

  test('given two questions when the panel draws then single keys jump and close', async ($, on) => {
    const { band, viewport } = await begin($, on, { [PATH]: many(2) }, { isFullscreen: true })

    const pane = await mountPanel($, viewport)

    const keys = (await pane.findAll({ type: 'Button' })).map((button: any) => [button.key, button.props.hotkey])
    expect(keys).toEqual([['close', 'x'], ['go-1', '1'], ['go-2', '2']])
    await pane.unmount()
    await band.unmount()
  })

  test('given points past nine when the panel draws then each jumps by its last digit unless that is taken', async ($, on) => {
    const points = [2, 11, 12, 21, 30].map(n => `## ${n} · P${n}?\ndetail`).join('\n\n')
    const { band, viewport } = await begin($, on, { [PATH]: `Next free: 31\n\n${points}` }, { isFullscreen: true })

    const pane = await mountPanel($, viewport)

    const rows = (await pane.findAll({ type: 'Button' })).filter((button: any) => button.key.startsWith('go-'))
    expect(rows.map((button: any) => button.props.hotkey)).toEqual(['2', '1', undefined, undefined, '0'])
    expect(rows.map((button: any) => button.text)).toEqual(['P2?', '11 · P11?', '12 · P12?', '21 · P21?', '30 · P30?'])
    await pane.unmount()
    await band.unmount()
  })

  test('given the classic display when a question opens then no panel opens by itself', async ($, on) => {
    const { band, panes } = await begin($, on, { [PATH]: QUESTION })

    expect(panes.size).toBe(0)
    await band.unmount()
  })

  test('given the classic display when the user runs the command then the panel opens', async ($, on) => {
    const { band, panes } = await begin($, on, { [PATH]: QUESTION })

    await $.command.run({ command: 'questions', args: '' } as any)

    expect(panes.size).toBe(1)
    await band.unmount()
  })

  test('given the user closed the panel when nothing changed then it stays closed and the band is back', async ($, on) => {
    const { band, lines, panes, clock } = await begin($, on, { [PATH]: QUESTION }, { isFullscreen: true })

    panes.clear()
    await clock.advance(6000)

    expect(panes.size).toBe(0)
    expect((await lines(band)).length).toBe(2)
    await band.unmount()
  })

  test('given numbered questions when the panel draws then the queue shows their numbers and the next free one', async ($, on) => {
    const { band, lines, viewport } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true })

    const pane = await mountPanel($, viewport)

    const shown = await lines(pane)
    const listed = (await pane.findAll({ type: 'Button' })).filter((button: any) => button.key.startsWith('go-')).map((button: any) => button.text)
    expect(shown).toContain('Next free: 9')
    expect(shown).toContain('7 · Merge S3 first?')
    expect(shown.some((text: string) => text.includes('Closed') || text.includes('Old?'))).toBe(false)
    expect(listed).toEqual(['Merge S3 first?', 'Ship?'])
    await pane.unmount()
    await band.unmount()
  })

  test('given only closed questions when it polls then no panel opens and the command still tells the next free number', async ($, on) => {
    const { band, lines, panes, viewport } = await begin($, on, { [PATH]: 'Next free: 9\n\n## Closed\n- 8 · Ship? -> yes\n' }, { isFullscreen: true })
    expect(panes.size).toBe(0)

    await $.command.run({ command: 'questions', args: '' } as any)
    const pane = await mountPanel($, viewport)

    expect(panes.size).toBe(1)
    expect(await lines(pane)).toContain('Nothing is waiting on you. Next free: 9')
    await pane.unmount()
    await band.unmount()
  })

  test('given a reply when the lead has not read it yet then the queue stays in the panel without its detail', async ($, on) => {
    const { band, lines, viewport } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true })
    const pane = await mountPanel($, viewport)

    await reply($, 'composer')

    expect(await lines(pane)).toContain('Next free: 9')
    expect(await lines(pane)).toContain('Reading your reply…')
    expect(await pane.findAll({ type: 'Markdown' })).toEqual([])
    await pane.unmount()
    await band.unmount()
  })

  test('given an open panel when the last question goes then the panel closes', async ($, on) => {
    const files = { [PATH]: QUESTION }
    const { band, panes, clock } = await begin($, on, files, { isFullscreen: true })

    files[PATH] = ''
    await clock.advance(4000)

    expect(panes.size).toBe(0)
    await band.unmount()
  })

  test('given a reply when the lead changes the queue then the detail is back before the turn ends', async ($, on) => {
    const files = { [PATH]: QUEUE }
    const { band, clock, viewport } = await begin($, on, files, { isFullscreen: true })
    const pane = await mountPanel($, viewport)
    await reply($, 'composer')

    files[PATH] = QUEUE.replace('more', 'more, and new')
    await clock.advance(4000)

    expect((await pane.findAll({ type: 'Markdown' })).length).toBe(2)
    await pane.unmount()
    await band.unmount()
  })
})

describe('the note to the lead', () => {
  test('given the panel shows when a point is added then the lead is told not to repeat it', async ($, on) => {
    const { band } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true })

    const done: any = await ask($)

    expect(done.context.join(' ')).toContain('do not repeat')
    await band.unmount()
  })

  test('given the classic display when a point is added then nothing is said', async ($, on) => {
    const { band } = await begin($, on, { [PATH]: QUEUE })

    const done: any = await ask($)

    expect(done.context).toBeUndefined()
    await band.unmount()
  })

  test('given the last reply came from another device when a point is added then nothing is said', async ($, on) => {
    const { band } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true })
    await reply($, 'bridge')

    const done: any = await ask($)

    expect(done.context).toBeUndefined()
    await band.unmount()
  })

  test('given the panel shows when another command runs then nothing is said', async ($, on) => {
    const { band } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true })

    const done: any = await ask($, 'git status')

    expect(done.context).toBeUndefined()
    await band.unmount()
  })

  test('given the panel shows when a point is revised then the lead is told not to repeat it', async ($, on) => {
    const { band } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true, answer: { result: {}, text: '7 revised. Next free: 8' } })

    const done: any = await ask($, 'doctrine-question revise 7')

    expect(done.context.length).toBe(1)
    await band.unmount()
  })

  for (const [name, options, more] of [
    ['the panel is a tab behind another', { isBehind: true }, {}],
    ['the window is too narrow for the panel', { isUnplaced: true }, {}],
    ['the script refused the point', { answer: { result: 'x', isError: true, text: 'nothing changed' } }, {}],
    ['nothing was added', { answer: { result: {}, text: 'no match' } }, {}],
    ['a subagent ran it', {}, { agentId: 'agent-1' }],
  ] as [string, any, any][]) {
    test(`given ${name} when the command ends then nothing is said`, async ($, on) => {
      const { band } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true, ...options })

      const done: any = await ask($, undefined, more)

      expect(done.context).toBeUndefined()
      await band.unmount()
    })
  }

  test('given a panel behind another when the band draws then it lists the points', async ($, on) => {
    const { band, lines } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true, isBehind: true })

    expect(await lines(band)).toContain('7 · Merge S3 first?')
    await band.unmount()
  })

  test('given a reply from a channel when a point is added then nothing is said until the user types at the terminal again', async ($, on) => {
    const { band } = await begin($, on, { [PATH]: QUEUE }, { isFullscreen: true })
    await reply($, 'channel')
    const away: any = await ask($)

    await reply($, 'composer')
    const back: any = await ask($)

    expect(away.context).toBeUndefined()
    expect(back.context.length).toBe(1)
    await band.unmount()
  })
})
