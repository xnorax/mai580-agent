# Graph diagrams per stage

Generated with `graph.get_graph().draw_mermaid()` (M01 S01 task). Regenerate after changing the wiring.


## M01 S01 single node

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	model(model)
	__end__([<p>__end__</p>]):::last
	__start__ --> model;
	model --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M01 S02 sequential workflow

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	analyze(analyze)
	generate(generate)
	review(review)
	__end__([<p>__end__</p>]):::last
	__start__ --> analyze;
	analyze --> generate;
	generate --> review;
	review --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M01 S03 routed system (stage 3)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	classify(classify)
	answer_general(answer_general)
	answer_policy(answer_policy)
	answer_gpa(answer_gpa)
	answer_course(answer_course)
	__end__([<p>__end__</p>]):::last
	__start__ --> classify;
	classify -. &nbsp;course_info&nbsp; .-> answer_course;
	classify -. &nbsp;other&nbsp; .-> answer_general;
	classify -. &nbsp;gpa&nbsp; .-> answer_gpa;
	classify -. &nbsp;policy&nbsp; .-> answer_policy;
	answer_course --> __end__;
	answer_general --> __end__;
	answer_gpa --> __end__;
	answer_policy --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M01 S04 routed system (stage 4)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	classify(classify)
	agent(agent)
	tools(tools)
	final_answer(final_answer)
	answer_policy(answer_policy)
	answer_general(answer_general)
	__end__([<p>__end__</p>]):::last
	__start__ --> classify;
	agent -.-> __end__;
	agent -.-> tools;
	classify -. &nbsp;course_info&nbsp; .-> agent;
	classify -. &nbsp;other&nbsp; .-> answer_general;
	classify -. &nbsp;policy&nbsp; .-> answer_policy;
	tools --> final_answer;
	answer_general --> __end__;
	answer_policy --> __end__;
	final_answer --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M01 S05 routed system (stage 5)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	classify(classify)
	agent(agent)
	tools(tools)
	answer_policy(answer_policy)
	answer_general(answer_general)
	__end__([<p>__end__</p>]):::last
	__start__ --> classify;
	agent -.-> __end__;
	agent -.-> tools;
	classify -. &nbsp;course_info&nbsp; .-> agent;
	classify -. &nbsp;other&nbsp; .-> answer_general;
	classify -. &nbsp;policy&nbsp; .-> answer_policy;
	tools --> agent;
	answer_general --> __end__;
	answer_policy --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M02 S06 routed system (stage 6)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	classify(classify)
	agent(agent)
	tools(tools)
	answer_policy(answer_policy)
	answer_general(answer_general)
	__end__([<p>__end__</p>]):::last
	__start__ --> classify;
	agent -.-> __end__;
	agent -.-> tools;
	classify -. &nbsp;course_info&nbsp; .-> agent;
	classify -. &nbsp;other&nbsp; .-> answer_general;
	classify -. &nbsp;policy&nbsp; .-> answer_policy;
	tools --> agent;
	answer_general --> __end__;
	answer_policy --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M02 S07 routed system (stage 7)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	load_profile(load_profile)
	remember(remember)
	classify(classify)
	agent(agent)
	tools(tools)
	answer_policy(answer_policy)
	answer_general(answer_general)
	__end__([<p>__end__</p>]):::last
	__start__ --> load_profile;
	agent -. &nbsp;__end__&nbsp; .-> remember;
	agent -.-> tools;
	answer_general --> remember;
	answer_policy --> remember;
	classify -. &nbsp;course_info&nbsp; .-> agent;
	classify -. &nbsp;other&nbsp; .-> answer_general;
	classify -. &nbsp;policy&nbsp; .-> answer_policy;
	load_profile --> classify;
	tools --> agent;
	remember --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M02 S08 routed system (stage 8)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	load_profile(load_profile)
	remember(remember)
	classify(classify)
	agent(agent)
	tools(tools)
	retrieve(retrieve)
	grounded_answer(grounded_answer)
	answer_general(answer_general)
	__end__([<p>__end__</p>]):::last
	__start__ --> load_profile;
	agent -. &nbsp;__end__&nbsp; .-> remember;
	agent -.-> tools;
	answer_general --> remember;
	classify -. &nbsp;course_info&nbsp; .-> agent;
	classify -. &nbsp;other&nbsp; .-> answer_general;
	classify -. &nbsp;policy&nbsp; .-> retrieve;
	grounded_answer --> remember;
	load_profile --> classify;
	retrieve --> grounded_answer;
	tools --> agent;
	remember --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M02 S09 routed system (stage 9)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	load_profile(load_profile)
	remember(remember)
	classify(classify)
	agent(agent)
	tools(tools)
	retrieve(retrieve)
	grounded_answer(grounded_answer)
	planner(planner)
	executor(executor)
	replanner(replanner)
	answer_general(answer_general)
	__end__([<p>__end__</p>]):::last
	__start__ --> load_profile;
	agent -. &nbsp;__end__&nbsp; .-> remember;
	agent -.-> tools;
	answer_general --> remember;
	classify -. &nbsp;course_info&nbsp; .-> agent;
	classify -. &nbsp;other&nbsp; .-> answer_general;
	classify -. &nbsp;planning&nbsp; .-> planner;
	classify -. &nbsp;policy&nbsp; .-> retrieve;
	executor --> replanner;
	grounded_answer --> remember;
	load_profile --> classify;
	planner --> executor;
	replanner -.-> executor;
	replanner -. &nbsp;__end__&nbsp; .-> remember;
	retrieve --> grounded_answer;
	tools --> agent;
	remember --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M02 S10 hybrid (stage 10)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	start_request(start_request)
	load_profile(load_profile)
	remember(remember)
	agent(agent)
	classify(classify)
	workflow(workflow)
	classify_complexity(classify_complexity)
	direct_answer(direct_answer)
	planner(planner)
	__end__([<p>__end__</p>]):::last
	__start__ --> start_request;
	agent --> remember;
	classify --> classify_complexity;
	classify_complexity -.-> agent;
	classify_complexity -.-> direct_answer;
	classify_complexity -.-> planner;
	classify_complexity -.-> workflow;
	direct_answer --> remember;
	load_profile --> classify;
	planner --> remember;
	start_request --> load_profile;
	workflow --> remember;
	remember --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M03 S11 agent subgraph with approval

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	agent(agent)
	tools(tools)
	approval(approval)
	__end__([<p>__end__</p>]):::last
	__start__ --> agent;
	agent -.-> __end__;
	agent -.-> approval;
	agent -.-> tools;
	approval -.-> agent;
	approval -.-> tools;
	tools --> agent;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M04 S14 agent subgraph with tool authorization + approval

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	agent(agent)
	tools(tools)
	tool_authorization(tool_authorization)
	approval(approval)
	__end__([<p>__end__</p>]):::last
	__start__ --> agent;
	agent -.-> __end__;
	agent -.-> tool_authorization;
	approval -.-> agent;
	approval -.-> tools;
	tool_authorization -.-> agent;
	tool_authorization -.-> approval;
	tool_authorization -.-> tools;
	tools --> agent;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```


## M04 S16 final system (xray: subgraphs expanded)

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	start_request(start_request)
	input_guard(input_guard)
	refuse(refuse)
	load_profile(load_profile)
	remember(remember)
	classify(classify)
	classify_complexity(classify_complexity)
	direct_answer(direct_answer)
	validate(validate)
	respond(respond)
	add_critique(add_critique)
	abstain(abstain)
	output_guard(output_guard)
	__end__([<p>__end__</p>]):::last
	__start__ --> start_request;
	abstain --> remember;
	add_critique --> agent\3a__start__;
	agent\3a__end__ --> validate;
	classify --> classify_complexity;
	classify_complexity -.-> agent\3a__start__;
	classify_complexity -.-> direct_answer;
	classify_complexity -.-> planner\3aplanner;
	classify_complexity -.-> workflow\3a__start__;
	direct_answer --> validate;
	input_guard -. &nbsp;ok&nbsp; .-> load_profile;
	input_guard -.-> refuse;
	load_profile --> classify;
	planner\3a__end__ --> validate;
	remember --> output_guard;
	respond --> remember;
	start_request --> input_guard;
	validate -.-> abstain;
	validate -.-> add_critique;
	validate -.-> respond;
	workflow\3a__end__ --> validate;
	output_guard --> __end__;
	refuse --> __end__;
	subgraph agent
	agent\3a__start__(<p>__start__</p>)
	agent\3aagent(agent)
	agent\3atools(tools)
	agent\3atool_authorization(tool_authorization)
	agent\3aapproval(approval)
	agent\3a__end__(<p>__end__</p>)
	agent\3a__start__ --> agent\3aagent;
	agent\3aagent -.-> agent\3a__end__;
	agent\3aagent -.-> agent\3atool_authorization;
	agent\3aapproval -.-> agent\3aagent;
	agent\3aapproval -.-> agent\3atools;
	agent\3atool_authorization -.-> agent\3aagent;
	agent\3atool_authorization -.-> agent\3aapproval;
	agent\3atool_authorization -.-> agent\3atools;
	agent\3atools --> agent\3aagent;
	end
	subgraph workflow
	workflow\3a__start__(<p>__start__</p>)
	workflow\3aretrieve(retrieve)
	workflow\3agrounded_answer(grounded_answer)
	workflow\3aeligibility_workflow(eligibility_workflow)
	workflow\3agpa_workflow(gpa_workflow)
	workflow\3acompose_answer(compose_answer)
	workflow\3a__end__(<p>__end__</p>)
	workflow\3a__start__ -.-> workflow\3aeligibility_workflow;
	workflow\3a__start__ -.-> workflow\3agpa_workflow;
	workflow\3a__start__ -.-> workflow\3aretrieve;
	workflow\3aeligibility_workflow --> workflow\3acompose_answer;
	workflow\3agpa_workflow --> workflow\3acompose_answer;
	workflow\3aretrieve --> workflow\3agrounded_answer;
	workflow\3acompose_answer --> workflow\3a__end__;
	workflow\3agrounded_answer --> workflow\3a__end__;
	end
	subgraph planner
	planner\3aplanner(planner)
	planner\3aexecutor(executor)
	planner\3areplanner(replanner)
	planner\3a__end__(<p>__end__</p>)
	planner\3aexecutor --> planner\3areplanner;
	planner\3aplanner --> planner\3aexecutor;
	planner\3areplanner -.-> planner\3a__end__;
	planner\3areplanner -.-> planner\3aexecutor;
	end
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```
