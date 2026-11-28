# Devpost draft — PathPilot AI (DRAFT, not submitted)

Corrected 2026-11-29 ~01:15 (4 fixes vs the version Xiangfeng pasted in chat:
U.S. News removed, scope corrected to global, master's-journey wording toned
down, subject-rank claim fixed; numbers added). Nothing here has been
submitted — submission is the user's step.
Deadline: 15:00 PST 28 Nov 2026 (07:00 Beijing 29 Nov 2026).

Live demo: https://pathpilot-ai-vert.vercel.app/
Code: https://github.com/Ding-hub6029/PathPilot-AI
Video: final/pathpilot-demo-final-v3.mp4 (3:13, 60 fps) — see
docs/VIDEO_NARRATION_SCRIPT.md and narration-full.srt (40 subtitle cues).

Numbers verified: 894 programmes / 148 institutions (QS top 100), 593
matchable, 41 applicants / 53 offers (netizen-shared, unverified), 6 locales,
1,076 pytest passed.

Do NOT claim in the submission: admission probabilities (the product gives
none), full coverage of every programme of every school (expansion is
computer + business + engineering so far, not every field), or that THE/ARWU
values are licensed (they are labelled: THE consent not obtained, ARWU reuse
permission not verified).

## Devpost description (paste-ready draft)

## Inspiration

The world is your campus, but figuring out how to get there can feel like navigating with a dozen maps. A university might list its course requirements on one page, explain international qualifications on another, and publish separate rules for language scores. Even after finding those pages, a student still has a practical question: *What should I do before I apply?*

That question inspired **PathPilot AI**, an application planning tool that connects university requirements to a student's next step.

## What it does

PathPilot AI is designed around separate journeys for undergraduate and taught master's applicants. Undergraduate applicants start with their secondary-school qualifications and subject choices. Master's applicants are checked against the taught programme's published degree and subject requirements.

The experience follows three steps:

1. **Check the evidence.** See which published requirements you meet, which you fall short of, and which still need confirmation.
2. **Explore what would change.** Adjust an assumption, such as a language-test score, and see which barriers would remain.
3. **Build a stronger application.** Turn gaps into weekly tasks with a concrete deliverable, a time estimate, and a way to check your progress.

The design also includes six interface languages and a separate view for consulting QS, Times Higher Education, and ShanghaiRanking (ARWU) by ranking edition.

The catalog covers 894 programmes from 148 institutions worldwide, alongside 41 community-shared applicant cases, and the codebase is guarded by 1,076 automated tests.

## How we built it

I used Muse as my AI development assistant and designed PathPilot around a rules engine and an AI planning layer. The rules engine evaluates the applicant's profile against published requirements. The AI explains those findings in plain language and proposes next steps based on the student's deadline, available time, and budget.

For an individual minimum score, the logic is straightforward. Let \(x\) be the reported score and \(t\) the published threshold:

$$
\text{Check}(x,t)=
\begin{cases}
\text{Needs verification}, & \text{if either value is unknown},\\
\text{Meets requirement}, & \text{if } x \geq t,\\
\text{Falls short}, & \text{if } x < t.
\end{cases}
$$

A language policy can contain several separate checks. If the overall score and writing score each have a minimum, the system evaluates them independently. The AI can explain the difference and suggest a practice plan, while the rule results stay tied to the published requirements.

## Challenges we ran into

The hardest design challenge was deciding when the evidence supports an answer. Admissions requirements can vary by program, intake, qualification system, and applicant background. A missing policy on degree equivalence should lead to a specific question for the admissions office.

Rankings and translation raised similar challenges. Rankings differ by edition — the same university can sit at a different position in QS, Times Higher Education and ShanghaiRanking (ARWU). A translated admissions rule must preserve the original numbers, exceptions, and scope, even when the wording changes considerably.

## Accomplishments that we're proud of

I'm proud of the decision-making flow behind PathPilot. A student who meets the overall language minimum but falls short in writing can identify the exact gap, explore a scenario, and turn it into a focused preparation task. The same flow can help another student find out whether a university recognizes a course as a prerequisite.

I'm also proud that undergraduate and master's applicants get distinct journeys. A high-school student exploring a subject and a graduate documenting advanced coursework need different questions and different plans.

## What we learned

An honest **"needs verification"** can be valuable when it explains what information is missing and who can confirm it. I also learned to distinguish three things that are easy to blur together: an official requirement, a suggestion for strengthening an application, and evidence that the student has completed a task.

That distinction gives the AI a useful job. It can help a student decide what to do this week and what to show at the end of it, while leaving admissions decisions to the university.

## What's next for PathPilot

The catalog already spans computing, business and engineering programmes from 148 institutions worldwide. Next, I want to validate both journeys with realistic applicant cases, check that requirements retain their meaning across all six languages, and expand the catalog as more program data can be verified.

I also want students to be able to revisit their plans after a new test result, course, or project and see exactly what changed, which gaps remain, and what to do next.
