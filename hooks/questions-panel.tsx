import type { EngineInterface, Register } from 'claude-code'

const PANEL = 'open-questions'
const TITLE = 'Waiting on you'
const POLL_MS = 2000
const MOST_ROWS = 5
const COLUMNS = 64
const MOST_LISTED = 8
const SCROLLBAR = 3

const cut = (text: string, width: number) => (text.length > width ? `${text.slice(0, Math.max(0, width - 1))}…` : text)

const split = (text: string) => {
  const parts: string[][] = []
  let isFenced = false
  for (const line of text.split('\n')) {
    if (/^\s*(```|~~~)/.test(line)) isFenced = !isFenced
    if (!isFenced && line.startsWith('## ')) parts.push([line])
    else parts.at(-1)?.push(line)
  }
  return parts.length > 0 ? parts.map(lines => lines.join('\n')) : [text]
}

const canDraw = (version: string) => {
  const [major = 0, minor = 0, patch = 0] = version.split('.').map(part => Number.parseInt(part, 10))
  return major !== 2 ? major > 2 : minor !== 1 ? minor > 1 : patch >= 337
}

const entries = (text: string) => split(text).map(part => {
  const [first = '', ...rest] = part.trim().split('\n')
  const source = rest.find(line => /^\*From: .*\*$/.test(line.trim()))
  const start = rest.findIndex(line => line.startsWith('**Recommended:'))
  const advice = start < 0 ? null : /^\*\*Recommended:\s*([^*]+)\*\*([\s\S]*)$/.exec(rest.slice(start).join('\n').trim())
  const detail = advice === null ? rest : rest.slice(0, start)
  return {
    heading: first.replace(/^## /, ''),
    from: source === undefined ? '' : source.trim().slice(1, -1),
    body: detail.filter(line => line !== source).join('\n').trim(),
    pick: advice?.[1]?.trim() ?? '',
    why: (advice?.[2] ?? '').replace(/\n/g, ' ').replace(/[*`]/g, ''),
  }
})

let questions = ''
let offered = ''
let isAnswering = false
let isFullscreen = false
let isPanelShown = false
let scratchDir: string | undefined

const load = async ($: EngineInterface) => {
  try {
    if (scratchDir === undefined) {
      scratchDir = ''
      const cwd = await $.session.cwd()
      const git = await $.process.run(['git', 'rev-parse', '--git-common-dir'], { cwd })
      const found = git.stdout.trim()
      const gitDir = /^([A-Za-z]:)?[\\/]/.test(found) ? found : `${cwd}/${found}`
      if (git.exitCode === 0) scratchDir = gitDir.replace(/\/[^/]*$/, '/.delivery-doctrine')
    }
    return scratchDir === '' ? '' : (await $.fs.read(`${scratchDir}/questions-${await $.session.id()}.md`)).trim()
  } catch {
    return ''
  }
}

const isSupported = async ($: EngineInterface) => {
  try {
    return canDraw((await $.session.version()).version)
  } catch {
    return false
  }
}

const refresh = async ($: EngineInterface) => {
  const latest = await load($)
  if (latest === '' && isPanelShown) await $.ui.close({ id: PANEL })
  if (latest === '') offered = ''
  if (latest !== '' && isFullscreen && !isAnswering && latest !== offered) {
    offered = latest
    await $.ui.open({ id: PANEL, title: TITLE, columns: COLUMNS })
  }
  const isShown = (await $.ui.panes()).some(pane => pane.id === PANEL && pane.isPlaced)
  if (latest !== questions || isShown !== isPanelShown) {
    questions = latest
    isPanelShown = isShown
    $.ui.invalidate('ui.render')
  }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    if ((await $.env.get('DOCTRINE_QUESTIONS')) === '0' || !(await isSupported($))) return next(e)
    await $.command.register({ name: 'questions', description: 'Show the questions waiting on you in a panel' })
    $.clock.every(POLL_MS, () => refresh($))

    return next(e)
  })

  on('command.run', { command: 'questions' }, async $ => {
    await refresh($)
    if (questions === '') return { text: 'No questions are waiting on you.' }
    offered = questions
    await $.ui.open({ id: PANEL, title: TITLE, columns: COLUMNS, focus: true })

    return { text: 'In the questions panel: ↑ ↓ scroll, 1-8 jump, x closes, Esc returns to the prompt.' }
  })

  on('prompt.submit', async ($, e, next) => {
    const entered = await next(e)
    const isReply = (e.origin.kind === 'composer' || e.origin.kind === 'bridge') && e.command === undefined
    if (isReply && entered.drop === undefined) {
      isAnswering = true
      $.ui.invalidate('ui.render')
    }

    return entered
  })

  on('turn.complete', async ($, e, next) => {
    if (e.agentId === undefined) {
      isAnswering = false
      await refresh($)
      $.ui.invalidate('ui.render')
    }

    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, ($, e, next) => {
    isFullscreen = e.viewport?.isFullscreen === true
    if (questions === '' || isAnswering || isPanelShown || e.props.hasSurvey) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    const asked = entries(questions)

    return (
      <Box flexDirection="column">
        <Text bold>{`${TITLE} (${asked.length}) · /questions for detail`}</Text>
        {asked.slice(0, MOST_ROWS).map(({ heading }, i) => (
          <Text wrap="truncate-end">{`${i + 1}. ${heading}`}</Text>
        ))}
        {asked.length > MOST_ROWS && <Text dimColor>{`+${asked.length - MOST_ROWS} more`}</Text>}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANEL }, ($, e) => {
    const { Box, Button, Markdown, Text } = $.ui.resolve(e)
    if (isAnswering) return <Text dimColor>Reading your reply…</Text>
    if (questions === '') return <Text dimColor>Nothing is waiting on you.</Text>
    const asked = entries(questions)
    const isList = asked.length > 1

    return (
      <Box flexDirection="column" rowGap={1}>
        <Box columnGap={2}>
          <Button key="close" role="dismiss" plain hotkey="x" onPress={() => $.ui.close({ id: PANEL })}>Close</Button>
          <Text dimColor>{e.props.isFocused ? '↑ ↓ scroll · Esc back' : '/questions to use the keys'}</Text>
        </Box>
        {isList && (
          <Box flexDirection="column">
            {asked.slice(0, MOST_LISTED).map(({ heading }, i) => (
              <Button key={`go-${i + 1}`} plain hotkey={`${i + 1}`} onPress={() => $.ui.scroll({ in: PANEL, to: { key: `question-${i + 1}` }, block: 'start' })}>
                {cut(heading, e.props.bodyColumns - 3)}
              </Button>
            ))}
            {asked.length > MOST_LISTED && <Text dimColor>{`+${asked.length - MOST_LISTED} more below`}</Text>}
          </Box>
        )}
        <Box flexDirection="column" rowGap={1} overflowY="scroll" paddingRight={SCROLLBAR}>
          {asked.map(({ heading, from, body, pick, why }, i) => (
            <Box key={`question-${i + 1}`} flexDirection="column" rowGap={1}>
              {isList && <Text color="subtle" wrap="clip">{'─'.repeat(Math.max(0, e.props.bodyColumns - SCROLLBAR))}</Text>}
              <Box flexDirection="column">
                <Text bold color="suggestion">{`${i + 1}. ${heading}`}</Text>
                {from !== '' && <Text italic color="inactive">{from}</Text>}
              </Box>
              {body !== '' && <Markdown text={body} />}
              {pick !== '' && <Text><Text bold color="success">{`Recommended: ${pick}`}</Text>{why}</Text>}
            </Box>
          ))}
        </Box>
      </Box>
    )
  })
}
