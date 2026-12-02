"""Flag mechanical writing problems in Korean text (rules 4, 5, 8, 9, 10 + AI-tell phrases).
Candidates only: a human decides what to change.
Usage: python lint_ko.py [--mode prose|bullet] FILE   (or text on stdin)
       python lint_ko.py --selftest
"""
import re
import sys

MAX_LEN = {'prose': 70, 'bullet': 90}
WORDY = ['수행하', '진행하', '실시하', '활용하', '제고', '도출', '기인', '상이하', '용이하', '소요되', '지양', '강구',
         '에 있어', '에 대한', '에 대해', '을 통해', '를 통해', '로 인해', '함에 따라', '이루어지', '이루어졌',
         '되어지', '보여지', '읽혀지', '하는 것이 가능', '가지고 있']
AI_TELL = ['화두가 되고', '현대 사회에서', '알아보겠습니다', '의 함정', '이 답이었다', '가 답이었다', '게임 체인저',
           '한눈에 보', '솔직하게 밝혀', '단순히', '뿐만 아니라', '핵심은', '결론적으로', '요약하자면', '라고 할 수 있',
           '것이 중요합니다', '것이 중요하다', '다양한', '효과적으로', '혁신적', '원활한', '체계적인', '시너지', '—']
CONNECTIVES = ['그리고', '그래서', '또한', '게다가', '따라서', '더불어', '아울러']
UI_CHAIN = re.compile(r'[가-힣A-Za-z0-9]+의\s+[가-힣A-Za-z0-9]+의\s')
SENT_SPLIT = re.compile(r'(?<=[.?!。])\s+|\n+')


def ending(s):
    s = re.sub(r'[\s.?!。"\')\]]+$', '', s)
    return s[-2:] if len(s) >= 2 else s


def lint(text, mode='prose'):
    out, prev_end, run = [], None, 0
    for ln, line in enumerate(text.splitlines(), 1):
        for sent in (x.strip() for x in SENT_SPLIT.split(line)):
            if not sent:
                continue
            if len(sent) > MAX_LEN[mode]:
                out.append((ln, f'긴 문장 {len(sent)}자 (>{MAX_LEN[mode]}): {sent[:40]}…'))
            if UI_CHAIN.search(sent):
                out.append((ln, f'"의" 연쇄: {UI_CHAIN.search(sent).group(0).strip()}'))
            out += [(ln, f'번역투/관료체: "{w}"') for w in WORDY if w in sent]
            out += [(ln, f'AI 티 표현: "{w}"') for w in AI_TELL if w in sent]
            first = re.sub(r'^[\-\*•·\d.)\s]+', '', sent).split(' ')[0].rstrip(',')
            if first in CONNECTIVES:
                out.append((ln, f'문장 앞 접속사: "{first}"'))
            if mode == 'prose':
                e = ending(sent)
                run = run + 1 if e == prev_end else 1
                prev_end = e
                if run == 3:
                    out.append((ln, f'같은 어미 3연속: "~{e}"'))
    return out


def selftest():
    bad = ('최근 자동화가 화두가 되고 있다. 팀의 업무의 효율을 제고하였다. 그리고 다시 읽었다. '
           '결론적으로 단순히 시간을 줄이는 것이 아니라 질을 높이는 일이라고 할 수 있다.\n'
           '이 문장은 일부러 아주 길게 써서 칠십 자를 넘기도록 만든 문장이며 쉼표 없이 계속 이어져서 읽는 사람이 숨이 찰 정도로 길다.')
    msgs = ' '.join(m for _, m in lint(bad))
    for want in ('화두가 되고', '"의" 연쇄', '"제고"', '문장 앞 접속사: "그리고"', '"결론적으로"', '"단순히"', '긴 문장'):
        assert want in msgs, want
    assert any('같은 어미 3연속' in m for _, m in lint('밥을 먹었다. 책을 읽었다. 잠을 잤었다.'))
    assert lint('지난 분기에 보고서 작성을 자동화했다. 3시간 걸리던 일이 40분으로 줄었다.') == []
    print('selftest ok')


def main():
    args = sys.argv[1:]
    if args == ['--selftest']:
        return selftest()
    mode = 'prose'
    if args[:1] == ['--mode']:
        mode, args = args[1], args[2:]
    text = open(args[0], encoding='utf-8').read() if args else sys.stdin.read()
    found = lint(text, mode)
    for ln, msg in found:
        print(f'{ln}: {msg}')
    print(f'-- {len(found)}개 후보 (모드: {mode})')


if __name__ == '__main__':
    main()
