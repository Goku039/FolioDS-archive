"""Compile reviewed stage facts into an offline objective list."""
from string import ascii_uppercase

ZONES = [*ascii_uppercase,"V'","Z'","Alpha","Beta","Gamma","Delta","Epsilon","Zeta","Eta","Theta","Iota"]
COLORS = "aqua blue green orange pink red silver white yellow".split()
RESCUES = dict(zip(('V','W','X','Y','Z',"V'","Z'"),'Rhea Operon Deimos Kronos Idana Artemis Neith'.split()))


def quests(text):
    out = ['# codes YAAE YAAP','# live YAAE-0','# selection',
           '# source https://gamefaqs.gamespot.com/ds/942703-arkanoid-ds/faqs/53571',
           '# source https://gamefaqs.gamespot.com/ds/942703-arkanoid-ds/faqs/51658',
           '# source https://github.com/libretro/libretro-database/tree/12c21cf79f1e/cht/Nintendo%20-%20Nintendo%20DS',
           '-|Clear Game / First route|Start in A. Clear five rounds and take one branch at each fork.|Reach the seventh row and hit the blue prison until it breaks.|Follow other branches to rescue the other pilots.',
           '-|Quest / Find a round|Beat the matching round in Clear Game or Uranoid to open its quest.|Use the stage number to find the target. Check the limit before serving.|Only some round fives have location hints. No result is inferred.',
           '-|Uranoid / Return trip|Finish the Clear Game routes and look for Uranoid in the menu.|Start at Alpha. Follow the branches to Eta, Theta or Iota.|Win the final battle on each path to open its last quest.']
    stages = [f'{z}-{i}' for z in ZONES for i in range(1,6)]
    for stage,line in zip(stages,text.splitlines(),strict=True):
        name,target,amount,limit,unit = line.split('|')
        zone,n = stage.split('-')
        if name!=stage or unit not in ('s','balls') or not limit.isdecimal() or not 1<=int(limit)<=600:
            raise ValueError(stage)
        key = 'Z'+zone.replace("'",'prime') if n=='5' and zone in ZONES[:28] else '-'
        if n=='5' and zone in RESCUES:
            if (target,amount)!=('rescue',RESCUES[zone]):
                raise ValueError(stage)
            goal = f'Free {amount} from the blue prison.'
            tip = 'Open a lane to the prison and keep hitting it until the pilot escapes.'
        elif n=='5' and zone in ZONES[-3:]:
            if (target,amount)!=('boss','alien'):
                raise ValueError(stage)
            goal = 'Defeat the Machine Alien.'
            tip = 'Keep the ball moving toward the boss. Cover the return before attacking.'
        else:
            if not amount.isdecimal() or not 1<=int(amount)<=999:
                raise ValueError(stage)
            blocks = 'block' if amount=='1' else 'blocks'
            if target=='any':
                goal = f'Break {amount} {blocks} of any color.'
                tip = 'Angle the first hit toward a dense group. Count only destroyed blocks.'
            elif target=='clear':
                goal = f'Clear all {amount} breakable blocks.'
                tip = 'Open a side passage first. Send the ball behind the remaining rows.'
            elif target in COLORS:
                goal = f'Break all {amount} {target} {blocks}.' if amount!='1' else f'Break the {target} block.'
                tip = ('Aim for repeat hits. Silver blocks can take several strikes.' if target=='silver'
                       else f'Locate the {target} targets first. Clear only the blocks in your way.')
            else:
                raise ValueError(stage)
        constraint = (f'Finish within {limit} seconds.' if unit=='s' else
                      'Use a single launch.' if limit=='1' else f'Use at most {limit} launches.')
        out.append('|'.join([key,'Quest / '+stage,goal,constraint,tip]))
    return '\n'.join(out)+'\n'


def compile_all(routes,packs,write):
    data = quests((routes/'YAAE.quests').read_text('ascii'))
    path = packs/'YAAE.walk'
    if write:
        path.write_text(data,'ascii')
    if path.read_text('ascii')!=data:
        raise ValueError('stale quest list')
