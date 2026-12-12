# Outreach drafts

**Principles.** One idea per email. Lead with their problem and a free, low-effort ask — not with a meeting. Personalise the first line (a real regulation, product, incident or role). No invented clients, logos or certifications. Check anti-spam / consent rules for each country (e.g. LGPD in Brazil) before sending in bulk; prefer a small number of researched emails over a large list.

**The hook — free mini-audit:** "Send me 20 anonymised sentences your team would give an AI assistant. I run them through the gateway and send back a one-page report: what a generic setup would have sent out, what stayed private, and what I could not catch." It costs them 10 minutes, shows evidence on their data, and the demo link makes the claim checkable before they reply.

Placeholders: `[Name]`, `[Company]`, `[your name]`, `[repo/demo link]`.

---

## English (Gulf, Egypt, Libya, general)
**Subject:** Your staff are already pasting client data into AI — can you prove where it goes?

Hi [Name],

[One personalised line, e.g. about their regulator, a recent AI announcement, or their role.]

I build a gateway that keeps sensitive requests on a model running inside your own infrastructure, sends only redacted, non-sensitive work to a frontier model, and produces an audit log whose history you check against an anchor that you keep — so not even I can rewrite it unnoticed. The detection is tuned for Gulf/Egyptian/Maghrebi Arabic, Arabizi and French — where generic redaction tools tend to miss names and IDs.

You can check the claim without talking to me: `python demo/run_demo.py` ([repo/demo link]) captures every payload that would leave the machine and searches it for the sensitive values, then tries to tamper with the audit log.

If useful: send 20 anonymised sentences your team would give an AI assistant and I will return a one-page report of what would have left, what stayed private, and what I missed. No cost, no commitment.

[your name]

---

## العربية (للخليج ومصر وليبيا)
**الموضوع:** موظفوكم يلصقون بيانات العملاء في أدوات الذكاء الاصطناعي — هل تستطيعون إثبات أين تذهب؟

السيد/ة [الاسم]،

[جملة أولى مخصّصة: جهة تنظيمية، أو إعلان حديث للشركة، أو دور المستلم.]

أبني بوابة تُبقي الطلبات الحساسة على نموذج يعمل داخل بنيتكم التحتية، ولا ترسل إلى النماذج المتقدمة إلا ما هو غير حساس بعد حجب البيانات الشخصية، وتنتج سجلّ تدقيق تتحققون من تاريخه عبر نقطة ارتكاز (anchor) تحتفظون بها أنتم، فلا أستطيع أنا نفسي إعادة كتابته دون أن يُكتشف. والكشف مضبوط على اللهجات الخليجية والمصرية والمغاربية والعربيزي والفرنسية، وهي المواضع التي تخطئ فيها أدوات الحجب العامة في الأسماء والأرقام.

يمكنكم التحقق من الادعاء دون التواصل معي: الأمر `python demo/run_demo.py` ([رابط المستودع]) يلتقط كل ما كان سيخرج من الجهاز ويبحث فيه عن القيم الحساسة، ثم يحاول التلاعب بسجل التدقيق.

وإن رغبتم: أرسلوا لي نحو 20 جملة مجهولة الهوية مما يطلبه فريقكم من مساعد ذكي، وسأعيد إليكم تقريرًا من صفحة واحدة: ما كان سيخرج، وما بقي خاصًّا، وما لم أستطع اكتشافه. دون مقابل ودون التزام.

[اسمك]

---

## Português (Brasil)
**Assunto:** Seus colaboradores já colam dados de clientes em IA — dá para provar para onde eles vão?

Olá [Nome],

[Uma frase personalizada: LGPD, setor regulado, cargo, anúncio recente.]

Desenvolvo um gateway que mantém as solicitações sensíveis em um modelo rodando dentro da sua própria infraestrutura, envia a modelos de fronteira apenas o que não é sensível e já anonimizado, e gera um log de auditoria cujo histórico você confere com uma âncora que fica com você — então nem eu consigo reescrevê-lo sem que seja detectado. A detecção cobre CPF/CNPJ e telefones brasileiros; **nomes em português dependem de uma camada de modelo local e ainda precisam ser medidos nos seus dados** — por isso proponho começar pela medição.

Você pode conferir a afirmação sem falar comigo: `python demo/run_demo.py` ([link do repositório]) captura tudo o que sairia da máquina, procura os valores sensíveis e tenta adulterar o log de auditoria.

Se fizer sentido: envie cerca de 20 frases anonimizadas que sua equipe pediria a um assistente de IA e devolvo um relatório de uma página — o que sairia, o que ficou privado e o que eu não consegui detectar. Sem custo e sem compromisso.

[seu nome]

---

## Follow-up (after 5–7 days, one only)
**Subject:** Re: [original]

Hi [Name] — one concrete thing instead of a reminder: the demo's output for a request containing an Egyptian national ID and a hard question is "stayed on the private model, 0 characters sent out". If that is the question your team is asking, I can run your own 20 sentences in the same way. If not, tell me and I will not write again.

## What to measure on this outreach
Sent · replies · mini-audits started · mini-audits returned · pilots. Adjust the hook from replies, not from guesses. Keep every real objection verbatim; it is more valuable than the emails.
