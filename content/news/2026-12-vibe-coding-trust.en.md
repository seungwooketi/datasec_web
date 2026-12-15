---
title: How far can we trust vibe coding?
date: 2026-12-15
author: seungwoo-kum
projects: ai-security-research
summary: AI now opens pull requests larger than a person can read, and many of us merge them anyway. Some thoughts on trusting code nobody reviewed, and on formal verification, an old research topic that is being mentioned again.
---

![A robotic arm keeps loading stacks of paper onto a conveyor belt while one person at a desk inspects a single sheet with a magnifying glass, and the rest of the stacks roll unread into a building](/assets/news/2026-12-vibe-coding-trust/hero.png)

It is getting hard to find a developer who still writes every line by hand. AI coding tools arrived only a short while ago, and as they improved, many developers moved to vibe coding without much ceremony.

I still write software now and then, and to be honest I cannot remember the last time I opened Visual Studio Code on my Mac. I mostly use Claude, and almost all of my development now happens in Claude Code inside Claude Desktop.

## Design in documents, implementation in sessions

The process starts from the use cases and requirements I give. Those are refined, functions are defined, functions are grouped into modules, and then the interfaces to those modules are defined. Each design step is saved as a document, and the functions are implemented in Claude sessions.

![A design flow from use cases, requirements, functions, modules and interfaces to the final product, and an implementation flow from a Claude session through a branch per function, a pull request and human review to a merge into main](/assets/news/2026-12-vibe-coding-trust/flow-en.png "Each design step is saved as a document, and the implementation reaches main through a branch and a pull request. Human review sits between the pull request and the merge.")

The work is tracked in several ways. Code lives on GitHub, of course: nothing goes straight to main, each function gets its own branch, and it is merged through a pull request. In the PR the developer checks that the function is well designed and correctly implemented, then gives the order to merge. The final check is done by a person, so the project stays under control.

... or does it?

## Pull requests nobody reviews

Development with AI produces a lot of artifacts: GitHub issues, comments on those issues, and finally the PR. AI works faster than a person and considers more aspects of the problem at once, so a single PR holds far more to review than I expected. It is no longer about reading one function or one file. I have to understand how Claude built the whole thing.

When a person writes the code, that person can explain the reasoning, the structure and the problem being solved. A vibe-coded PR is different. A large result appears all at once, with no human hand in it, and reviewing it properly takes real time and effort.

... so, in truth, I merge most PRs with almost no review.

## Luckily, I was not alone

Merging code I had not properly reviewed has felt like a debt I carry around. Yesterday, at the winter joint workshop of the KIPS (Korea Information Processing Society) AI Systems and Data Security & Privacy research groups, a talk by Yunchan Ji of Samsung SDS on automating secure development with agents gave me an odd kind of comfort: I am not alone.

According to the talk, as vibe coding spreads, many developers no longer review PRs themselves, and this unreviewed, AI-generated code is being recognized as a threat to the stability and security of systems.

Public surveys say much the same. In a Sonar [survey](https://www.sonarsource.com/company/press-releases/sonar-data-reveals-critical-verification-gap-in-ai-coding/) of more than 1,100 developers published early this year, 96% said they do not fully trust AI-generated code to be functionally correct, yet only 48% said they always check it before committing. We do not trust it, and we do not check it either. On the security side, a Veracode [report](https://www.businesswire.com/news/home/20250730694951/en) that gave 80 coding tasks to more than 100 LLMs found security flaws in 45% of the generated code.

## Back to the fundamentals of development and management

In this context formal verification, a research topic from decades ago, is starting to be mentioned as another tool for making vibe-coded software dependable.

Formal verification means writing down the properties a program must satisfy as a specification, and proving mathematically that the code always satisfies it. The idea goes back at least to Hoare's 1969 [paper](https://doi.org/10.1145/363235.363259). The obstacle was cost. For seL4, a verified operating system kernel, about 8,700 lines of C needed roughly 200,000 lines of proof and about 20 person-years as of 2009. Outside a few fields such as avionics and cryptography, it rarely paid off.

AI may change that. In a [post](https://martin.kleppmann.com/2025/12/08/ai-formal-verification.html) late last year, Martin Kleppmann pointed out that AI has become quite good at writing proofs, and that hallucination does not matter here because a proof checker rejects any invalid proof. Instead of people reviewing AI-written code, the AI proves that its own code is correct. There is even a word for it, "vericoding", by analogy with vibe coding. A [benchmark paper](https://arxiv.org/abs/2509.22908) that tested LLMs on 12,504 formal specifications reported success rates from 27% in Lean to 82% in Dafny. The gap is still wide, but the numbers appear to be improving quickly.

![Two paragraphs from Martin Kleppmann's post saying he would rather have the AI prove its code correct than have humans review it, and that the proof checker rejects any invalid proof](/assets/news/2026-12-vibe-coding-trust/kleppmann-quote.png "From Martin Kleppmann, 'Prediction: AI will make formal verification go mainstream' (2025-12-08). Source: martin.kleppmann.com")

![Title and abstract of the vericoding benchmark paper, which defines vericoding in contrast to vibe coding and reports success rates of 27% in Lean, 44% in Verus/Rust and 82% in Dafny on 12,504 formal specifications](/assets/news/2026-12-vibe-coding-trust/vericoding-abstract.png "Title and abstract of Bursuc et al., 'A benchmark for vericoding: formally verified program synthesis' (arXiv:2509.22908). Source: arxiv.org")

This does not settle the question. Once proofs are automated, the difficulty moves to the specification: someone still has to check that the proven property is the one we actually wanted. Perhaps the human role is shifting from reading code to writing down use cases, requirements and interfaces more precisely.

## So, how far can we trust it?

Coding itself will keep getting easier with AI. Managing development so that it stays efficient, reliable and safe is a different matter, and it will need a good deal more thought. How much of an AI-written PR do you read before you merge?

---

The center's related work is listed on the [Research](/en/research/) page. This post also appears on the author's [personal blog](https://seungwoo.datasec.work/blog/2026/vibe-coding-trust/).
