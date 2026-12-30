import sys
t=sys.stdin.read()
if '<cursor/>' in t:
    print('<insert>let masked = mask_email(e.email)\n    masked</insert><done/>')
elif 'your previous reply' in t:
    print('<reason>メールと電話を固定の伏せ字にします。</reason><assumption>桁数は検査していません</assumption><replacement>\n    "action=${e.action} user=${e.user} email=${e.email[0..1]}***${e.email[e.email.find("@") ?? 0..e.email.len()]} phone=***-****-${e.phone[e.phone.len() - 4..e.phone.len()]}"\n</replacement><done/>')
elif '出典' in t and '質問' in t or 'cite' in t.lower() and 'replacement' not in t:
    print('line は email をそのまま出力します [src/log.blood:8]。\n存在しない出典 [src/nope.blood:3]。\n仮定: 監視側の形式は未確認')
else:
    print('<reason>試し</reason><replacement>\n    mask(e)\n</replacement><done/>')
