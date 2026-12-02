"""Flag mechanical writing problems in Korean text (rules 4, 5, 8, 9, 10 + AI-tell phrases).
Candidates only: a human decides what to change.
Usage: python lint_ko.py [--mode prose|bullet] FILE   (or text on stdin)
       python lint_ko.py --selftest
Word lists mirror references/word-swaps.md: change both together.
"""
import argparse
import re
import sys

MAX_LEN = {'prose': 70, 'bullet': 90}
WORDY = ['수행하', '진행하', '실시하', '활용하', '이용하', '제고', '도출', '기인', '상이하', '용이하', '상기한', '금번', '금일',
         '익일', '소요되', '감안', '요망', '협조 바람', '확인 바람', '지양', '지향하', '구축', '강구', '상당한', '상당히',
         '에 있어', '데 있어', '에 대한', '에 대해', '을 통해', '를 통해', '로 인해', '함에 따라', '를 가지', '을 가지',
         '에 위치하', '로부터의', '요구된', '이루어지', '이루어졌', '되어지', '보여지', '읽혀지', '하는 것이 가능', '가지고 있']
AI_TELL = ['화두가 되고', '현대 사회에서', '알아보겠습니다', '의 함정', '이 답이었다', '가 답이었다', '게임 체인저',
           '한눈에 보', '솔직하게 밝혀', '단순히', '뿐만 아니라', '핵심은', '결론적으로', '요약하자면', '라고 할 수 있',
           '것이 중요합니다', '것이 중요하다', '다양한', '효과적으로', '혁신적', '원활한', '체계적인', '시너지',
           '매우', '정말', '굉장히', '—', '–']
WHY_HEADING = re.compile(r'^왜\s.*까\?$')
CONNECTIVES = ['그리고', '그래서', '또한', '게다가', '따라서', '더불어', '아울러', '즉']
# nouns that already end in 의, so "회의 결과의 정리" is not a 의 chain
UI_NOUNS = ('회의', '주의', '의의', '협의', '논의', '합의', '정의', '동의', '문의', '토의', '건의', '강의', '편의',
            '결의', '심의', '모의', '호의', '예의')
SENT_SPLIT = re.compile(r'(?<=[.?!。])\s+|\n+')


def ending(s):
    """Last syllable plus the batchim of the one before, so 했다/샀다/갔다 all give 'ㅆ다'."""
    s = re.sub(r'[\s.?!。"\')\]]+$', '', s)
    if len(s) < 2:
        return s
    prev, last = s[-2], s[-1]
    if '가' <= prev <= '힣':
        jong = (ord(prev) - 0xAC00) % 28
        if jong:
            return chr(0x11A7 + jong) + last
    return prev + last


def ui_chain(sent):
    words = [w.strip('.,?!:;()"\'') for w in sent.split()]
    for a, b, _ in zip(words, words[1:], words[2:]):
        if all(len(w) > 1 and w.endswith('의') and not w.endswith(UI_NOUNS) for w in (a, b)):
            return f'{a} {b}'
    return None


def lint(text, mode='prose'):
    out, prev_end, run = [], None, 0
    for ln, line in enumerate(text.splitlines(), 1):
        for sent in (x.strip() for x in SENT_SPLIT.split(line)):
            if not sent:
                continue
            if len(sent) > MAX_LEN[mode]:
                out.append((ln, f'긴 문장 {len(sent)}자 (>{MAX_LEN[mode]}): {sent[:40]}…'))
            chain = ui_chain(sent)
            if chain:
                out.append((ln, f'"의" 연쇄: {chain}'))
            out += [(ln, f'번역투/관료체: "{w}"') for w in WORDY if w in sent]
            out += [(ln, f'AI 티 표현: "{w}"') for w in AI_TELL if w in sent]
            body = re.sub(r'^[#\-\*•·\d.)\s]+', '', sent)
            if WHY_HEADING.match(body):
                out.append((ln, 'AI 티 표현: "왜 ~일까?" 질문형'))
            first = body.split(' ')[0].rstrip(',')
            if first in CONNECTIVES:
                out.append((ln, f'문장 앞 접속사: "{first}"'))
            if mode == 'prose':
                e = ending(sent)
                run = run + 1 if e == prev_end else 1
                prev_end = e
                if run == 3:
                    tail = re.sub(r'[\s.?!。"\')\]]+$', '', sent)[-2:]
                    out.append((ln, f'같은 어미 3연속: "~{tail}"'))
    return out


def selftest():
    bad = ('최근 자동화가 화두가 되고 있다. 팀의 업무의 효율을 제고하였다. 그리고 다시 읽었다. '
           '결론적으로 단순히 시간을 줄이는 것이 아니라 질을 높이는 일이라고 할 수 있다.\n'
           '이 문장은 일부러 아주 길게 써서 칠십 자를 넘기도록 만든 문장이며 쉼표 없이 계속 이어져서 읽는 사람이 숨이 찰 정도로 길다.')
    msgs = ' '.join(m for _, m in lint(bad))
    for want in ('화두가 되고', '"의" 연쇄', '"제고"', '문장 앞 접속사: "그리고"', '"결론적으로"', '"단순히"', '긴 문장'):
        assert want in msgs, want
    assert any('같은 어미 3연속' in m for _, m in lint('밥을 먹었다. 책을 읽었다. 잠을 잤었다.'))
    assert any('같은 어미 3연속' in m for _, m in lint('회의를 했다. 밥을 샀다. 집에 갔다.'))
    assert lint('지난 분기에 보고서 작성을 자동화했다. 3시간 걸리던 일이 40분으로 줄었다.') == []
    assert lint('전기가 끊겨요. 점검 때문이에요. 영향이 없어요. 모두 멈춰요.') == []
    assert not any('연쇄' in m for _, m in lint('주간 회의 결과의 정리를 했다.'))
    msgs = ' '.join(m for _, m in lint('금번 구축을 감안했다.\n매우 좋다.\n즉 이것이다.\n## 왜 이렇게 될까?\nA – B'))
    for want in ('"금번"', '"구축"', '"감안"', '"매우"', '"즉"', '질문형', '"–"'):
        assert want in msgs, want
    print('selftest ok')


def main():
    p = argparse.ArgumentParser(description='Flag mechanical writing problems in Korean text.')
    p.add_argument('--mode', choices=sorted(MAX_LEN), default='prose')
    p.add_argument('--selftest', action='store_true')
    p.add_argument('file', nargs='?')
    a = p.parse_args()
    if a.selftest:
        return selftest()
    text = open(a.file, encoding='utf-8').read() if a.file else sys.stdin.read()
    found = lint(text, a.mode)
    for ln, msg in found:
        print(f'{ln}: {msg}')
    print(f'-- {len(found)}개 후보 (모드: {a.mode})')


if __name__ == '__main__':
    main()
