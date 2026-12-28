# Initial statement

The user's words, 2026-12-27, kept as written. One link to a shared
conversation is replaced by a bracketed note because this repository is public.
Code fences were added around the commands.

---

PS helper will be a general project that helps problem solving and competitive programming.
Read ps-checklist, andmy ps/ folder in advance for references.

1. keeping a github repo of my solution codes.

I am trying to organize my PS codes into a repo.
I am collecting the library of problems in PS checklist repo, and I have to match the solution files to some kind of problem identification, and put those up in a repo.

so I can maybe register a folder or c++ file to a problem using cli? I'm not sure about the design

2. some kind of cli, just to help set up ps/cp folders

first, check if icpc world final packages sample test cases like 1.in, 1.out, 1.ans

I run commands like the following when preparing for a contest

```
mkdir AA BB CC DD EE FF GG HH II JJ KK LL MM
g++ -o -Wfatal-errors -o main main.cpp && ./main < 1.in
touch main.cpp 1.in
```

so that I can later do

```
cd AA
(keyboard up button) touch main.cpp 1.in
(keyboard up button) g++ -o -Wfatal-errors -o main main.cpp && ./main < 1.in
```

I am not sure but maybe something can help me with this?

Also, maybe the CLI can help me do hard jobs like, using AI to find out the bug (given the problems links and information of course), or running a data maker (or using AI) to give me counterexamples to analyze.

3. ps training process

Look at [link to a shared ChatGPT conversation, omitted]. Tell me if you can't read it.

I am trying to formalize a problem solving process into this.

1. think about the solution idea using pencil and paper.
2. think about how to implement it using pencil and paper.
3. implement it.

The whole idea is to minimize the time spent on 3, and also getting the implementation correct (in one go, both compilable and AC), clean, and readable to others.

Maybe we can support this process by a timer for each phases, uploading evidences for each phases (picture of the paper maybe, or me speaking out the solution, I plan to improve this skill too), and code uploaded, this connects back to 1.

Also, we can use AI to auto-generate a mkdocs blog of my own solutions using the evidences, and also AI feedbacks of my codes and solution sketch.
Also, we may use AI to get help in processes if I get stuck.

4. Any more suggestions to help me get better for SWE interviews?

---

[Plans index](README.md)
