# Architecture request prompt

Copy, fill in and give to your coding assistant with the `new-architecture` skill.

```text
Organization: <name, country, industry, approximate size>
Request for architecture work: <who sponsors it, which decision it informs, by when>
Scope: <whole enterprise | business unit | segment>; horizon <baseline date> to <target date>
Mode: <sourced only | sourced + labelled inferences | illustrative (inventions allowed)>
Sources: <annual report, website, press releases, regulator filings, internal docs>
Known strategy and drivers: <mergers, regulation, cost targets, growth bets>
Known systems or platforms: <if any>
Out of scope: <e.g. physical network design, HR systems>
Parts beyond the core: <none | technology, interfaces, value-streams, risks, requirements, decisions, principles, stakeholders, governance>
Depth: <light | standard | deep> — expected rough counts per phase, if any
Data project path, group and architecture ID: <path>, <group>, <id>
```

Depth guide (not a target): light ≈ 25 capabilities, 20 applications,
6 work packages; standard ≈ 50 capabilities, 50 applications, 20 work packages, with
8–14 principles if that part is added; deep goes further only where the request needs it.
