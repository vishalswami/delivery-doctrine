import type { EngineInterface, Register } from 'claude-code'

const PANEL = 'open-questions'
const TITLE = 'Waiting on you'
const POLL_MS = 2000
const MOST_ROWS = 5
const COLUMNS = 64
const MOST_LISTED = 8
const SCROLLBAR = 3
const SEEN = 'The panel beside the conversation shows this point to the user in full: do not repeat it in your message. End the message with one line naming every open point, `Open: 7, 8`.'

const cut = (text: string, width: number) => (text.length > width ? `${text.slice(0, Math.max(0, width - 1))}…` : text)

const split = (text: string) => {
  const parts: string[][] = []
  let isFenced = false
  for (const line of text.split('\n')) {
    if (/^\s*(```|~~~)/.test(line)) isFenced = !isFenced
    if (!isFenced && line.startsWith('## ')) parts.push([line])
    else parts.at(-1)?.push(line)
  }
  return parts.map(lines => lines.join('\n'))
}

const queue = (text: string) => {
  const parts = split(text)
  const end = parts.findIndex(part => /^## Closed\s*(\n|$)/.test(part))
  const open = end < 0 ? parts : parts.slice(0, end)
  const isPlain = parts.length === 0 && !text.startsWith('Next free: ')
  return { open: isPlain ? text : open.join('\n').trim(), next: /^Next free: Q?\d+/.exec(text)?.[0] ?? '' }
}

const names = (headings: string[]) => headings.map((heading, i) => /^Q?(\d+) · /.exec(heading)?.[1] ?? `${i + 1}`)

const label = (heading: string, i: number) => (/^Q?\d+ · /.test(heading) ? heading : `${i + 1}. ${heading}`)

const rows = (headings: string[]) => {
  const numbers = names(headings)
  const taken = new Set(numbers.filter(number => number.length === 1))
  return headings.map((heading, i) => {
    const number = numbers[i] ?? ''
    if (number.length === 1) return { hotkey: number, text: heading.replace(/^Q?\d+ · /, '') }
    const digit = number.slice(-1)
    if (taken.has(digit)) return { text: heading }
    taken.add(digit)
    return { hotkey: digit, text: heading }
  })
}

const canDraw = (version: string) => {
  const [major = 0, minor = 0, patch = 0] = version.split('.').map(part => Number.parseInt(part, 10))
  return major !== 2 ? major > 2 : minor !== 1 ? minor > 1 : patch >= 337
}

const entries = (text: string) => (split(text).length > 0 ? split(text) : [text]).map(part => {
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
let nextFree = ''
let offered = ''
let isAnswering = false
let isAway = false
let isFullscreen = false
let isPanelShown = false
let scratchDir: string | undefined

const openPanel = ($: EngineInterface) => {
  offered = questions
  return $.ui.open({ id: PANEL, title: TITLE, columns: COLUMNS, focus: true })
}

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
  const { open: latest, next } = queue(await load($))
  if (latest !== questions) isAnswering = false
  if (latest === '' && questions !== '' && isPanelShown) await $.ui.close({ id: PANEL })
  if (latest === '') offered = ''
  if (latest !== '' && isFullscreen && !isAnswering && latest !== offered) {
    offered = latest
    await $.ui.open({ id: PANEL, title: TITLE, columns: COLUMNS })
  }
  const isShown = (await $.ui.panes()).some(pane => pane.id === PANEL && pane.isPlaced && pane.isShown)
  if (latest !== questions || next !== nextFree || isShown !== isPanelShown) {
    questions = latest
    nextFree = next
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
    if (questions === '' && nextFree === '') return { text: 'No questions are waiting on you.' }
    await openPanel($)

    return { text: 'In the questions panel: ↑ ↓ scroll, a number jumps, x closes, Esc returns to the prompt.' }
  })

  on('prompt.submit', async ($, e, next) => {
    const entered = await next(e)
    if (['composer', 'bridge', 'channel'].includes(e.origin.kind)) isAway = e.origin.kind !== 'composer'
    const isReply = (e.origin.kind === 'composer' || e.origin.kind === 'bridge') && e.command === undefined
    if (isReply && entered.drop === undefined) {
      isAnswering = true
      $.ui.invalidate('ui.render')
    }

    return entered
  })

  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const done = await next(e)
    if (e.agentId !== undefined || isAway || !/doctrine-question\s+(add|revise)\b/.test(e.command)) return done
    if (done.deny !== undefined || done.isError || !/^\d+ (added|revised|reopened)\. /m.test(done.text ?? '')) return done
    await refresh($)

    return isFullscreen && isPanelShown ? { ...done, context: [...(done.context ?? []), SEEN] } : done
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
    if (e.props.hasSurvey || (questions === '' && nextFree === '')) return next(e)
    const { Box, Button, Text } = $.ui.resolve(e)
    const asked = questions === '' ? [] : entries(questions)
    if (asked.length === 0 || isAnswering || isPanelShown) {
      if (nextFree === '') return next(e)
      const open = asked.length === 0 ? 'Nothing open' : `Open: ${names(asked.map(({ heading }) => heading)).join(', ')}`
      return <Text dimColor>{isAnswering ? nextFree : `${open} · ${nextFree}`}</Text>
    }

    return (
      <Box flexDirection="column">
        <Box columnGap={2}>
          <Text bold>{[`${TITLE} (${asked.length})`, nextFree].filter(part => part !== '').join(' · ')}</Text>
          <Button key="open" plain hotkey="o" onPress={() => openPanel($)}>open</Button>
        </Box>
        {asked.slice(0, MOST_ROWS).map(({ heading }, i) => (
          <Text wrap="truncate-end">{label(heading, i)}</Text>
        ))}
        {asked.length > MOST_ROWS && <Text dimColor>{`+${asked.length - MOST_ROWS} more`}</Text>}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANEL }, ($, e) => {
    const { Box, Button, Markdown, Text } = $.ui.resolve(e)
    if (questions === '') return <Text dimColor>{`Nothing is waiting on you.${nextFree === '' ? '' : ` ${nextFree}`}`}</Text>
    const asked = entries(questions)
    const isList = asked.length > 1 || nextFree !== ''

    return (
      <Box flexDirection="column" rowGap={1}>
        <Box columnGap={2}>
          <Button key="close" role="dismiss" plain hotkey="x" onPress={() => $.ui.close({ id: PANEL })}>Close</Button>
          <Text dimColor>{e.props.isFocused ? '↑ ↓ scroll · Esc back' : 'click for the keys'}</Text>
        </Box>
        {isList && (
          <Box flexDirection="column">
            {nextFree !== '' && <Text dimColor>{nextFree}</Text>}
            {rows(asked.slice(0, MOST_LISTED).map(({ heading }) => heading)).map(({ hotkey, text }, i) => (
              <Button key={`go-${i + 1}`} plain {...(hotkey === undefined ? {} : { hotkey })} onPress={() => $.ui.scroll({ in: PANEL, to: { key: `question-${i + 1}` }, block: 'start' })}>
                {cut(text, e.props.bodyColumns - 3)}
              </Button>
            ))}
            {asked.length > MOST_LISTED && <Text dimColor>{`+${asked.length - MOST_LISTED} more below`}</Text>}
          </Box>
        )}
        {isAnswering && <Text dimColor>Reading your reply…</Text>}
        <Box flexDirection="column" rowGap={1} overflowY="scroll" paddingRight={SCROLLBAR}>
          {(isAnswering ? [] : asked).map(({ heading, from, body, pick, why }, i) => (
            <Box key={`question-${i + 1}`} flexDirection="column" rowGap={1}>
              {isList && <Text color="subtle" wrap="clip">{'─'.repeat(Math.max(0, e.props.bodyColumns - SCROLLBAR))}</Text>}
              <Box flexDirection="column">
                <Text bold color="suggestion">{label(heading, i)}</Text>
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
