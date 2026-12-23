"use strict";

// Indexed by the paper's arXiv ID so a board can rename its path. These
// small worked examples use illustrative inputs, never benchmark estimates.
// Each input describes its Python name, label, choices and initial value.
// The calculate function and Python print the rows in the same order.
const paperExperiments = {
  // AuxGeoWAM
  "2612.21728": {
    page:3, title:"How much geometry survives the noise?",
    concept:"A point map stores a 3D coordinate at each valid pixel. Mix one clean coordinate with a fixed noise sample of 2.",
    inputs:[["clean","Coordinate",[2,4,6,8],4],["t","Time τ",[0,.25,.5,.75,1],.5]],
    rows:["Clean contribution","Noise contribution","Noisy coordinate"],
    calculate:(x,t)=>[t*x,(1-t)*2,t*x+(1-t)*2],
    python:"signal = t * clean\nnoise = (1 - t) * 2\nprint(signal, noise, signal + noise)",
    steps:"Scale the coordinate by τ.|Scale noise by the remaining fraction.|Add the terms. At τ = 1 the model sees the clean coordinate."
  },
  // BiSeek
  "2612.20721": {
    page:3, intervals:true, title:"Which video interval wins?",
    concept:"Split the handoff into two moments. Each gets a start score and an end score, called logits. Start 1 scores 2 and end 2 scores 0. Adjust the other scores. Can the highest sum describe an event that runs backwards?",
    inputs:[["s","Start at 2",[1,2,3,5,7],5],["e","End at 1",[0,2,4,6],4]],
    rows:["Unit 1 only","Both units","Unit 2 only"],
    calculate:(s,e)=>[2+e,2,s],
    python:"print(2 + e, 2 + 0, s + 0)",
    steps:"List the three valid intervals.|Sum the start and end scores for each.|Choose the highest sum. The tempting pair from 2 to 1 is invalid."
  },
  // CollaParte and Fermata
  "2612.17541": {
    page:8, title:"Will the robot leave before the cue?",
    concept:"A chunk is a sequence of planned actions. Suppose the first movement is planned for tick M, and the partner signals at tick C. A perfect gate can hold the motion.",
    inputs:[["move","Planned tick",[1,2,4,6,8],2],["cue","Cue tick",[1,2,4,6,8],6]],
    rows:["Planned departure","Gated departure","Ticks held"],
    calculate:(m,c)=>[m,Math.max(m,c),Math.max(c-m,0)],
    python:"gated = max(move, cue)\nprint(move, gated, gated - move)",
    steps:"Mark the first predicted movement.|Require the cue before releasing it.|Subtract the planned tick from the release tick to find the extra wait."
  },
  // ColorGUI
  "2612.18323": {
    page:22, title:"How much history fits on the next turn?",
    concept:"The operator needs a record of past actions. Model a compressor that replaces each group of four 100-token actions with a short summary.",
    inputs:[["actions","Past actions",[4,8,12,16],8],["summary","Tokens per summary",[50,100,200,400],100]],
    rows:["Raw tokens","Summary tokens","Tokens saved"],
    calculate:(n,s)=>[100*n,n*s/4,n*(100-s/4)],
    python:"raw = actions * 100\nused = actions // 4 * summary\nprint(raw, used, raw - used)",
    steps:"Count the raw action tokens.|Multiply groups of four by the summary length.|Compute the saving. A smaller history can still omit a critical instruction."
  },
  // CoWISE
  "2612.18226": {
    page:5, title:"How much feedback reaches the prediction?",
    concept:"Advantage measures performance relative to a baseline. For a reviewed prediction, λ shares the trajectory signal with the world model.",
    inputs:[["adv","Advantage",[-4,-2,0,2,4],2],["weight","Weight λ",[0,.25,.5,.75,1],.25]],
    rows:["Agent signal","Prediction signal"],
    calculate:(a,w)=>[a,a*w],
    python:"print(adv, weight * adv)",
    steps:"The agent gets the full advantage for the sequence of actions.|Multiply by λ for the reviewed prediction. The weight can shrink the signal or turn it off."
  },
  // Echo-RoboWorld
  "2612.18985": {
    page:6, title:"How does the motion gate change a feature?",
    concept:"A residual adds a correction to a feature. Use starting position 3 and a one-dimensional motion encoder that returns the displacement unchanged.",
    inputs:[["position","New position",[0,1,3,5,7],7],["gate","Gate",[0,.25,.5,.75,1],.5]],
    rows:["Displacement","Gated correction"],
    calculate:(x,g)=>[x-3,(x-3)*g],
    python:"delta = position - 3\nprint(delta, gate * delta)",
    steps:"Subtract the starting position.|Scale by the gate. A closed gate removes even a large displacement."
  },
  // Endless Harness
  "2612.22220": {
    page:3, title:"How much space does pruning free?",
    concept:"A context window limits the material an agent can see. In a 1,000-token span, preserve selected evidence verbatim and shrink the rest to a summary.",
    inputs:[["keep","Evidence tokens",[0,100,300,500],300],["size","Summary tokens",[50,100,250,500],100]],
    rows:["Original span","Still visible","Freed tokens"],
    calculate:(k,s)=>[1000,k+s,1000-k-s],
    python:"visible = keep + size\nprint(1000, visible, 1000 - visible)",
    steps:"Separate evidence from compressible text.|Add the summary to the untouched evidence.|Subtract from the original span. Keeping more evidence leaves less space for new messages."
  },
  // EraseAnything
  "2612.20776": {
    page:5, title:"Where does one denoising step land?",
    concept:"A latent is a compressed representation of an image or video. Start one latent component at 1 with noise level 0.8 and follow a predicted velocity.",
    inputs:[["level","Next noise level",[0,.2,.4,.6,.8],.6],["v","Velocity",[-3,-1,0,1,3],3]],
    rows:["Initial value","Change","Next value"],
    calculate:(n,v)=>[1,(n-.8)*v,1+(n-.8)*v],
    python:"delta = (level - 0.8) * v\nprint(1, delta, 1 + delta)",
    steps:"Start with one component of the compressed image.|Multiply the change in noise level by velocity.|Add it to the latent. Lowering the noise reverses the sign of the velocity term."
  },
  // Fish Realtime
  "2612.21664": {
    page:6, title:"Do shorter turns make a shorter call?",
    concept:"Per-turn and per-call costs answer different questions. Compare a call with four 100-token reasoning turns to one with a different speaking pattern.",
    inputs:[["turns","Turns",[3,4,5,6,8,10],6],["tokens","Tokens per turn",[25,50,75,100],75]],
    rows:["Original call tokens","Revised call tokens"],
    calculate:(n,t)=>[400,n*t],
    python:"print(4 * 100, turns * tokens)",
    steps:"Multiply the original turns by their length.|Compare totals. More turns can offset cheaper reasoning within each turn."
  },
  // FLEx
  "2612.21487": {
    page:4, title:"Can failure history reverse a token preference?",
    concept:"A logit ranks a possible next token. Token A scores 4 on the clean prompt. Token B scores 3 on both prompts.",
    inputs:[["failed","A after failure",[0,2,4,6,8],6],["weight","Contrast λ",[0,.25,.5,1,2],.5]],
    rows:["A before contrast","A after contrast","B after contrast"],
    calculate:(f,w)=>[4,4+w*(4-f),3],
    python:"adjusted = 4 + weight * (4 - failed)\nprint(4, adjusted, 3)",
    steps:"First score A without the failed attempt.|Subtract A’s score with the failure from its original score. Scale that difference by λ and add it to the original.|Compare against B. Contrast penalizes A when the failed history favors it."
  },
  // Freehand
  "2612.02442": {
    page:3, title:"What does a timeout cost?",
    concept:"A timeout stops a command after a chosen delay. Give the agent 60 seconds and assume a single attempt with no startup cost.",
    inputs:[["runtime","Seconds needed",[5,15,30,45,60],30],["limit","Timeout (s)",[5,15,30,45,60],15]],
    rows:["Required seconds","Elapsed seconds","Seconds remaining"],
    calculate:(r,l)=>[r,Math.min(r,l),60-Math.min(r,l)],
    python:"elapsed = min(runtime, limit)\nprint(runtime, elapsed, 60 - elapsed)",
    steps:"Compare command duration with the timeout.|Stop at the earlier boundary.|Subtract elapsed time from 60. If elapsed time falls short of the required time, the attempt fails."
  },
  // HarnessWorld
  "2612.15249": {
    page:5, title:"When is a setup edit worth choosing?",
    concept:"A planner can score predicted sequences before executing a first edit. Compare a path scoring 6 twice to a setup edit scoring 2 followed by a potential repair.",
    inputs:[["repair","Repair score",[2,4,6,8,10],10],["weight","Later weight",[0,.25,.5,.75,1],.75]],
    rows:["Steady path","Setup and repair"],
    calculate:(r,w)=>[6,2*(1-w)+w*r],
    python:"print(6, (1 - weight) * 2 + weight * repair)",
    steps:"Both steps on the steady path score 6. A weighted average of them is still 6.|Weight the possible repair and give the remaining weight to setup. Compare that average with 6."
  },
  // ICAD
  "2612.20787": {
    page:4, title:"Can normalization hide a sustained shift?",
    concept:"Use a normal reference window with mean 10. Compare a constant query at its own mean to the same query centered on the reference.",
    inputs:[["query","Query mean",[4,8,10,12,16],12],["sd","Reference SD",[1,2,3,6],2]],
    rows:["Standardized shift","After asinh","Self-centered shift"],
    calculate:(q,s)=>[(q-10)/(s+1e-5),Math.asinh((q-10)/(s+1e-5)),0],
    python:"from math import asinh\nz = (query - 10) / (sd + 1e-5)\nprint(z, asinh(z), 0)",
    steps:"Subtract the reference mean and divide by its standard deviation plus ε.|Apply inverse hyperbolic sine to compress large shifts.|Compare with subtracting the query’s own mean, which erases this shift."
  },
  // Lento
  "2612.18627": {
    page:4, title:"Where does the return gap come from?",
    concept:"Return is cumulative reward. Assume an unrestricted optimum of 100. A limited robot interface sets a ceiling on what a policy can earn.",
    inputs:[["ceiling","Interface ceiling",[80,85,90,95,100],90],["score","Learned return",[50,60,70,75,80],75]],
    rows:["Interface gap","Learning gap","Total gap"],
    calculate:(c,s)=>[100-c,c-s,100-s],
    python:"print(100 - ceiling, ceiling - score, 100 - score)",
    steps:"Subtract the ceiling from 100.|Subtract the learned return from the ceiling.|Add the gaps. Changing only the ceiling redistributes the same total shortfall."
  },
  // LingSante
  "2612.16318": {
    page:26, title:"Which token updates survive the outcome gate?",
    concept:"A teacher scores a sampled token whose rollout probability was 0.2. Use unit task weight and a task with the success gate enabled.",
    inputs:[["teacher","Teacher probability",[.05,.1,.2,.4,.8],.1],["success","Success (1 = yes)",[0,1],1]],
    rows:["Original signal","Gated signal"],
    calculate:(p,y)=>[Math.log(p/.2),y?Math.max(0,Math.log(p/.2)):Math.log(p/.2)],
    python:"from math import log\nd = log(teacher / 0.2)\nprint(d, max(0, d) if success else d)",
    steps:"Divide the teacher probability by the probability at sampling time, then take the natural logarithm.|On success, clip a negative update to zero. On failure, preserve the signed signal."
  },
  // Model Space Programming
  "2612.20369": {
    page:4, title:"How many overlapping labels fit?",
    concept:"A single-label decoder can assign only one class at a pixel. Compare its capacity with separate binary masks for overlapping objects.",
    inputs:[["objects","Objects at pixel",[1,2,3,4],2],["masks","Mask channels",[1,2,3,4],2]],
    rows:["Required labels","Single-label capacity","Possible mask hits"],
    calculate:(n,m)=>[n,1,Math.min(n,m)],
    python:"print(objects, 1, min(objects, masks))",
    steps:"Count objects covering the pixel.|A single winning class can represent one membership.|Allocate one mask per object. Enough channels allow a solution but do not guarantee learning it."
  },
  // MTVEdit
  "2612.20174": {
    page:10, title:"What does the edit mask preserve?",
    concept:"A mask marks where to apply the teacher’s correction. At one position the student currently predicts 5.",
    inputs:[["correction","Correction",[-4,-2,0,2,4],2],["mask","Mask (1 = edit)",[0,1],1]],
    rows:["Student prediction","Unmasked target","Masked target"],
    calculate:(c,m)=>[5,5+c,5+c*m],
    python:"print(5, 5 + correction, 5 + mask * correction)",
    steps:"Start with the student prediction.|Apply the entire correction, even if this position should stay fixed.|Now multiply the correction by the mask. A zero mask protects this position."
  },
  // Nex N3
  "2612.19608": {
    page:3, title:"How far does a pipeline fix reach?",
    concept:"A data pipeline produces repeated batches. Suppose ten of every 100 examples fail a check. Compare repairing one batch to preventing the same errors in every batch.",
    inputs:[["batches","Batches",[1,2,5,10],5],["fixed","Fixable per batch",[0,2,5,8,10],8]],
    rows:["Original failures","After one batch repair","After pipeline repair"],
    calculate:(b,f)=>[10*b,10*b-f,(10-f)*b],
    python:"total = 10 * batches\nprint(total, total - fixed, (10 - fixed) * batches)",
    steps:"Count all failures.|Deduct a one-time correction from the first batch.|Apply the same prevention to every batch. This assumes a recurring defect and a reliable check."
  },
  // NexTron
  "2612.20313": {
    page:12, title:"How much layer state stays on the GPU?",
    concept:"HBM is GPU memory. Assume 1 GiB of persistent state per layer, with no sharding. Host staging keeps only the active and prefetched layers on the GPU.",
    inputs:[["layers","Layer count",[4,8,16,32],16],["window","Layers staged",[1,2,3,4],2]],
    rows:["Resident GiB","Staged GiB","Freed GiB"],
    calculate:(l,w)=>[l,w,l-w],
    python:"print(layers, window, layers - window)",
    steps:"Count the full layer state.|Keep only the staging window in HBM.|Subtract to find space available for other uses. Activations, transfer time and buffers are omitted."
  },
  // OpenSauce
  "2612.17072": {
    page:6, title:"How many commands need adaptation?",
    concept:"A skill describes intent independently of robot commands. Imagine a sequence of steps, each requiring one command on the new platform. Only some commands transfer unchanged.",
    inputs:[["steps","Skill steps",[4,8,12,16],8],["shared","Reusable commands",[0,1,2,3,4],2]],
    rows:["Required commands","Directly reusable","Need adaptation"],
    calculate:(n,s)=>[n,s,n-s],
    python:"print(steps, shared, steps - shared)",
    steps:"List the intended actions.|Match each to an available target command.|Count missing mappings. Test the adapted commands because matching names alone cannot verify behavior."
  },
  // PreMortem
  "2612.21234": {
    page:3, title:"How large is the signed latency gain?",
    concept:"A patch is measured against its starting code. For latency, a lower measurement is better, so a decrease earns a positive gain.",
    inputs:[["start","Starting ms",[50,80,100,120],100],["end","Patched ms",[40,60,80,100,120],80]],
    rows:["Raw change (%)","Oriented gain (%)"],
    calculate:(s,e)=>[100*(e-s)/s,100*(s-e)/s],
    python:"change = 100 * (end - start) / start\nprint(change, -change)",
    steps:"Divide the change in latency by the starting latency and express it as a percentage.|Reverse the sign to reward lower latency."
  },
  // Qwen-Image
  "2612.18943": {
    page:7, title:"How much reference work can be reused?",
    concept:"A key/value cache stores attention features. Count reference-token projections when the mask and fixed timestep keep the reference prefix unchanged.",
    inputs:[["tokens","Reference tokens",[64,128,256,512],128],["steps","Denoising steps",[1,2,4,8,16],8]],
    rows:["Without reuse","With prefix cache","Projections avoided"],
    calculate:(t,s)=>[t*s,t,t*(s-1)],
    python:"print(tokens * steps, tokens, tokens * (steps - 1))",
    steps:"Count a fresh reference projection on every step.|Cache the first projection and reuse it.|Subtract the two counts. The changing target still requires work each step."
  },
  // RSI-Compass
  "2612.18769": {
    page:7, title:"Did the ability to improve change?",
    concept:"Compare two evolution runs on matched tasks and budgets. Each gain measures improvement over that branch’s own starting score. This is the proposed recursive test.",
    inputs:[["original","Original gain",[-2,0,2,5,8],5],["updated","Updated gain",[-2,0,2,5,8],8]],
    rows:["Original gain","Updated gain","Difference in gains"],
    calculate:(a,b)=>[a,b,b-a],
    python:"print(original, updated, updated - original)",
    steps:"Measure the gain from evolving the original agent.|Repeat from the updated agent.|Subtract the first gain from the second. A stronger starting score alone is insufficient."
  },
  // RSI-Drift
  "2612.21771": {
    page:4, title:"How much did the silent change cost?",
    concept:"A paired evaluation gives both branches the same ten later tickets. Count how many each branch solves after only one branch experiences a rule change.",
    inputs:[["stable","Stable solves",[0,2,4,6,8,10],10],["changed","Changed solves",[0,2,4,6,8,10],4]],
    rows:["Stable rate (%)","Changed rate (%)","Drop (points)"],
    calculate:(s,c)=>[10*s,10*c,10*(s-c)],
    python:"print(10 * stable, 10 * changed, 10 * (stable - changed))",
    steps:"Divide the unchanged branch’s solved count by ten and convert to a percentage.|Compute the same percentage for the branch that experienced the change.|Subtract the changed rate from the stable rate. A negative drop means the changed branch solved more."
  },
  // RSI token efficiency
  "2612.22689": {
    page:1, title:"Are fewer examples worth another call?",
    concept:"A harness chooses how often to call the model and what each call includes. Start with four 1,000-token calls and count input and output together.",
    inputs:[["calls","Revised calls",[1,2,4,6,8],6],["size","Tokens per call",[250,500,750,1000],500]],
    rows:["Original tokens","Revised tokens","Savings"],
    calculate:(n,s)=>[4000,n*s,4000-n*s],
    python:"used = calls * size\nprint(4000, used, 4000 - used)",
    steps:"Count all tokens across the original task.|Multiply revised calls by their average size.|Check the savings, then separately check that task quality still passes the acceptance threshold."
  },
  // ScaleMore
  "2612.22658": {
    page:5, title:"How much does motion affect the loss?",
    concept:"A training loss measures prediction error. The joint objective gives the motion loss a coefficient of 0.1 before adding it to the action loss.",
    inputs:[["action","Action loss",[.1,.2,.4,.8],.4],["motion","Motion loss",[0,1,2,4,8],2]],
    rows:["Action term","Motion term","Joint loss"],
    calculate:(a,m)=>[a,.1*m,a+.1*m],
    python:"term = 0.1 * motion\nprint(action, term, action + term)",
    steps:"Keep the action term unchanged.|Multiply motion error by 0.1.|Add both terms. A large motion error can outweigh action error even at this smaller coefficient."
  },
  // Self-Shot
  "2612.20074": {
    page:5, title:"What context survives an episode boundary?",
    concept:"Live memory belongs to one episode. A retained demonstration can carry information into the next. Assume a 50-token instruction and an accepted example after the first attempt.",
    inputs:[["episode","Episode",[1,2,3],2],["demo","Demo tokens",[50,100,200,400],100],["live","Live tokens",[0,50,100,200],50]],
    rows:["Instruction and live memory","Retained demonstration","Total tokens"],
    calculate:(e,d,l)=>[50+l,e>1?d:0,50+l+(e>1?d:0)],
    python:"kept = demo if episode > 1 else 0\nprint(50 + live, kept, 50 + live + kept)",
    steps:"Add the instruction and current memory.|Use no demonstration in episode one. Later episodes can reuse a reviewed attempt.|Add the retained example once, even after several episodes."
  },
  // SENS
  "2612.20551": {
    page:3, title:"Which accuracy gaps earn selection weight?",
    concept:"The teacher and student answer the same question repeatedly. A disagreement score weights the part of the accuracy gap that favors the teacher.",
    inputs:[["teacher","Teacher accuracy",[.2,.5,.8,1],.8],["student","Student accuracy",[.2,.5,.8,1],.5],["score","Disagreement",[0,.25,.5,1],.5]],
    rows:["Signed gap","Positive gap","Selection weight"],
    calculate:(t,s,a)=>[t-s,Math.max(t-s,0),a*Math.max(t-s,0)],
    python:"gap = teacher - student\nprint(gap, max(gap, 0), score * max(gap, 0))",
    steps:"Subtract student accuracy from teacher accuracy.|Clip negative gaps to zero.|Multiply by disagreement. High disagreement alone cannot give weight to a reversed gap."
  },
  // SiliconCoder
  "2612.09384": {
    page:5, title:"Which tokens contribute to a repair update?",
    concept:"A loss mask assigns weight zero to prompt tokens. Count a 40-token reflection plus the repaired continuation as supervised positions.",
    inputs:[["prompt","Prompt tokens",[50,100,200,400],200],["repair","Repair tokens",[20,40,80,160],80]],
    rows:["All tokens","Masked prompt","Supervised positions"],
    calculate:(p,r)=>[p+40+r,p,40+r],
    python:"print(prompt + 40 + repair, prompt, 40 + repair)",
    steps:"Count prompt, reflection and repair tokens.|Mask out the prompt, including any supplied answer.|Count the remaining positions. A longer prompt need not create more training targets."
  },
  // StreamJIT
  "2612.15490": {
    page:5, title:"What is the chance of exactly one alert?",
    concept:"Two frames are valid for one event. Assume independent alert decisions. Missing the event and sending duplicate alerts both fail the request.",
    inputs:[["a","Frame 1 probability",[0,.25,.5,.75,1],.75],["b","Frame 2 probability",[0,.25,.5,.75,1],.25]],
    rows:["First only","Second only","Exactly one"],
    calculate:(a,b)=>[a*(1-b),(1-a)*b,a*(1-b)+(1-a)*b],
    python:"first = a * (1 - b)\nsecond = (1 - a) * b\nprint(first, second, first + second)",
    steps:"Multiply the first alert probability by the chance of silence on frame two.|Compute the opposite sequence.|Add these mutually exclusive paths. Two certain alerts give zero success."
  },
  // SuperArt
  "2612.10413": {
    page:3, title:"Where does a hinged part end up?",
    concept:"A hinge is a special case of screw motion with no translation along the axis. Place a point on the positive x-axis and rotate it about the origin.",
    inputs:[["radius","Radius",[1,2,3,4],2],["degrees","Angle (°)",[0,30,45,60,90,135,180],60]],
    rows:["Initial x","Rotated x","Rotated y"],
    calculate:(r,d)=>[r,r*Math.cos(d*Math.PI/180),r*Math.sin(d*Math.PI/180)],
    python:"from math import cos, sin, radians\na = radians(degrees)\nprint(radius, radius * cos(a), radius * sin(a))",
    steps:"The point starts one radius to the right of the hinge.|Multiply the radius by the cosine of the angle to find its horizontal position.|Multiply by the sine to find its vertical position. The distance from the hinge stays fixed."
  },
  // Valen Decision
  "2612.19976": {
    page:5, title:"How much probability lies inside the box?",
    concept:"The highest-scoring location proposes a box. A second location in that box adds probability to its confidence. The remaining mass is spread across smaller outside locations.",
    inputs:[["peak","Peak mass",[.35,.4,.5,.6],.5],["extra","Other mass inside",[0,.1,.2,.3],.2]],
    rows:["Peak alone","Box confidence","Outside mass"],
    calculate:(p,e)=>[p,p+e,1-p-e],
    python:"print(peak, peak + extra, 1 - peak - extra)",
    steps:"Choose the box proposed by the peak.|Sum all probability inside it.|Subtract this total from one to find outside mass. A fixed peak can yield different box confidence."
  },
  // WaveRL
  "2612.18324": {
    page:5, title:"Does silence inflate the speech reward?",
    concept:"A log score closer to zero means higher probability. Two speech units score −2 and −4. Add silent units and compare average scores at unit reward scale.",
    inputs:[["count","Silent units",[0,1,2,4,8],1],["score","Silence log score",[-4,-3,-2,-1,-.1],-.1]],
    rows:["All units","Speech only"],
    calculate:(n,s)=>[(-6+n*s)/(2+n),-3],
    python:"print((-6 + count * score) / (2 + count), (-2 - 4) / 2)",
    steps:"Add all log scores and divide by the full count.|Average just the speech scores. Easy silence can raise the unmasked score with identical speech."
  },
  "2612.11568": {
    page:5, title:"Does a wider top guess pay off?",
    concept:"An 8-line reply has one gold line, line 3, that the next user message addresses. The top predicted group P1 is a run of consecutive lines.",
    inputs:[["start","First line of P1",[1,2,3,4],2],["size","Lines in P1",[1,2,3,4],2]],
    rows:["Hit@1","Precision@1"],
    calculate:(s,k)=>{const h=s<=3&&s+k-1>=3?1:0;return [h,h/k];},
    python:"hit = 1 if start <= 3 <= start + size - 1 else 0\nprint(hit, hit / size)",
    steps:"Check if the selected lines contain line 3. Any group that includes it earns one hit.|Precision@1 divides the gold lines found by the size of P1, so wide guesses score lower."
  },
  "2612.18501": {
    page:5, title:"How much does the milestone cap cost?",
    concept:"A verified result q maps linearly to points: 0 at a lower anchor of 40, 20 at a reference of 50 and 100 at an advance target of 56. The milestone reached caps the score.",
    inputs:[["level","Milestone L",[0,1,2,3,4],3],["q","Verified result q",[40,45,50,53,56],53]],
    rows:["Points π(q)","Milestone cap","Final score"],
    calculate:(l,q)=>{const pi=q<=50?2*(q-40):20+80*(q-50)/6;const c=[10,15,20,50,100][l];return [pi,c,Math.min(c,pi)];},
    python:"pi = 2 * (q - 40) if q <= 50 else 20 + 80 * (q - 50) / 6\ncap = [10, 15, 20, 50, 100][level]\nprint(pi, cap, min(cap, pi))",
    steps:"Interpolate q between the anchors to get π(q).|Look up the cap for the milestone reached.|Take the minimum. Beating the reference without reaching L4 earns at most 50."
  },
  "2612.19038": {
    page:6, title:"Why put the camera in the prompt?",
    concept:"Keep the car’s center 200 pixels to the right of the image center. Change the focal length or the distance to the car. Its actual width stays at 1.8 metres.",
    inputs:[["focal","Focal length (px)",[500,1000,2000],1000],["depth","Depth z (m)",[2,4,8],4]],
    rows:["Center x (m)","Pixel width of a 1.8 m car"],
    calculate:(f,z)=>[200*z/f,f*1.8/z],
    python:"print(200 * depth / focal, focal * 1.8 / depth)",
    steps:"Multiply the offset in pixels by depth and divide by focal length. This gives the sideways distance in metres.|A longer focal length makes the same car appear wider. Divide by depth to see how that effect changes with distance."
  },
  "2612.22396": {
    page:13, title:"How many views does World Memory keep?",
    concept:"Each round, an entity's memory is its compatible old references plus new segmented crops, capped at four images. References that no longer match a changed appearance are discarded first.",
    inputs:[["old","Compatible old references",[0,1,2,3,4],2],["new","New crops this round",[0,1,2,4,6],2]],
    rows:["Candidates","References kept","Dropped by the cap"],
    calculate:(o,n)=>[o+n,Math.min(o+n,4),Math.max(o+n-4,0)],
    python:"candidates = old + new\nprint(candidates, min(candidates, 4), max(candidates - 4, 0))",
    steps:"Pool the compatible old references with this round's crops.|Keep at most four, preferring clear and complementary views.|The rest are dropped, so memory stays compact across rounds."
  },
  "2612.22573": {
    page:5, title:"How much does a polar patch count in the loss?",
    concept:"Compare two patches in a panorama. The equator patch has error 1. Move the other patch toward the pole by increasing its latitude. Should its error still count as much?",
    inputs:[["lat","Latitude φ (°)",[0,30,60,75,85],60],["err","Error E",[0,1,2,4,8],4]],
    rows:["Plain mean","Weight cos φ","Weighted mean D"],
    calculate:(p,e)=>{const w=Math.cos(p*Math.PI/180);return [(1+e)/2,w,(1+w*e)/(1+w)];},
    python:"import math\nw = math.cos(math.radians(lat))\nprint((1 + err) / 2, w, (1 + w * err) / (1 + w))",
    steps:"First give both patches the same weight.|A patch covers less of the sphere near the pole. Its weight is the cosine of its latitude. At the equator this is 1.|Divide the weighted error sum by the weight sum. Near the poles the over-sampled patch barely moves the loss."
  },
  "2612.22951": {
    page:5, title:"What 2D box does the video model see?",
    concept:"The engine projects a 3D box under the camera and keeps the tight rectangle around its visible pixels. Take a 2 m wide box centered on the view axis, focal length 0.5 in image widths, and a nearer box hiding everything left of an edge.",
    inputs:[["depth","Depth (m)",[2,4,8,16],4],["edge","Occluder edge",[0,.3,.5,.7],.5]],
    rows:["Projected width","Visible left edge","Visible width"],
    calculate:(z,o)=>{const l=.5-.5/z,r=.5+.5/z;return [r-l,Math.min(Math.max(l,o),r),Math.max(r-Math.max(l,o),0)];},
    python:"left = 0.5 - 0.5 * 1 / depth\nright = 0.5 + 0.5 * 1 / depth\nvisible_left = min(max(left, edge), right)\nprint(right - left, visible_left, max(right - max(left, edge), 0))",
    steps:"Project both box edges: farther boxes shrink toward the center.|Cut away the part behind the nearer box.|Keep the tight rectangle of what remains. Width 0 means the entity is fully hidden and omitted."
  },
  "2612.23279": {
    page:12, title:"Does one layer dominate the mix?",
    concept:"Each layer gets a score. A softmax converts the scores into shares that sum to one. Give one layer a lead over the others, whose scores are all zero.",
    inputs:[["d","Logit lead d",[0,.5,1,2,4],1],["layers","Hidden states",[5,13,25],25]],
    rows:["Favoured layer weight","Each other layer","Favoured ÷ uniform"],
    calculate:(d,n)=>{const z=Math.exp(d)+n-1;return [Math.exp(d)/z,1/z,n*Math.exp(d)/z]},
    python:"import math\nz = math.exp(d) + layers - 1\nprint(math.exp(d) / z, 1 / z, layers * math.exp(d) / z)",
    steps:"The leading layer gets exp(d) votes. Divide by the total votes to find its share.|Each other layer gets one vote out of that same total.|Compare the favoured layer’s share with an equal split. Equal scalars give a plain average of all layers."
  },
  "2612.28817": {
    page:7, title:"Does wandering drain the energy budget?",
    concept:"A High-Level episode starts at 100 energy units; travel, blocking and invalid interact calls cost energy, and first-time milestones give some back. Suppose the agent is also blocked for 4 s and reaches two milestones worth 3 each.",
    inputs:[["metres","Metres walked",[10,30,50,70,90],30],["invalid","Invalid interacts",[0,1,3,5,10],3]],
    rows:["Travel cost","Blocking and invalid calls","Energy left (0 = fail)"],
    calculate:(m,k)=>[m,2*4+5*k,Math.max(0,100-m-(2*4+5*k)+2*3)],
    python:"penalty = 2 * 4 + 5 * invalid\nprint(metres, penalty, max(0, 100 - metres - penalty + 2 * 3))",
    steps:"Charge one unit per metre walked.|Add 2 per blocked second and 5 per invalid interact.|Subtract from 100 and add the milestone refunds. Trial-and-error clicking can end the episode."
  },
  "2612.29160": {
    page:7, title:"How much time does overlapping expert copies save?",
    concept:"A layer needs some experts that only the SSD holds and some that are already in host RAM. Suppose an SSD read takes 4 ms per expert and a host-to-GPU copy takes 1 ms per expert.",
    inputs:[["misses","SSD misses",[0,1,2,4],2],["host","Host-only hits",[0,2,4,8],4]],
    rows:["Serial ms","Overlapped ms","Time saved ms"],
    calculate:(m,h)=>[4*m+(h+m),Math.max(4*m,h)+m,4*m+(h+m)-(Math.max(4*m,h)+m)],
    python:"serial = 4 * misses + (host + misses) * 1\noverlap = max(4 * misses, host * 1) + misses * 1\nprint(serial, overlap, serial - overlap)",
    steps:"Add the SSD reads and every host-to-GPU copy for the serial time.|Copy the host hits while the SSD read runs, then copy the misses.|Subtract. Only the order changes, so the layer's output is the same."
  },
  "2612.29238": {
    page:23, title:"Can a frozen video pass the memory test?",
    concept:"A memory test compares a return frame with the earlier frame from the same viewpoint. Suppose a gate credits the match only when the camera first moved at least 0.5 pose units away.",
    inputs:[["similarity","Return similarity",[.5,.7,.9,1],1],["departure","Farthest distance from start",[0,.25,.5,.75,1],0]],
    rows:["Similarity score","Gate passed (1 = yes)","Credited revisit score"],
    calculate:(s,d)=>[s,d>=.5?1:0,d>=.5?s:0],
    python:"gate = 1 if departure >= 0.5 else 0\nprint(similarity, gate, similarity * gate)",
    steps:"Measure how similar the return frame is to the earlier frame.|Check from the camera poses that the camera really left.|Credit the similarity only when the gate passes. A frozen video matches perfectly but never leaves."
  },
  // Muse Glimmer 30B
  "2610.24628": {
    page:2, title:"How fast does the agent’s memory grow?",
    concept:"Take a block of four layers. A global layer caches every token so far. A local layer caches only the latest 2 thousand. Counts are in thousands of token entries.",
    inputs:[["context","Conversation, thousand tokens",[1,2,8,32,128],8],["full","Global layers of four",[1,2,3,4],1]],
    rows:["All layers global","Mixed layers","Entries saved"],
    calculate:(n,g)=>[4*n,g*n+(4-g)*Math.min(n,2),(4-g)*(n-Math.min(n,2))],
    python:"mixed = full * context + (4 - full) * min(context, 2)\nprint(4 * context, mixed, 4 * context - mixed)",
    steps:"Give every layer the whole conversation.|Cap each local layer at its window and let the global layers grow.|Subtract. Nothing is saved until the conversation outgrows the window."
  },
  // DeepSeek-V4.1-Flash
  "2609.19969": {
    page:9, title:"How much reading can the upper layers skip?",
    concept:"A 40-layer model reads a prompt. The lower layers process every token. The upper layers process only the last 128 tokens. One layer handling one token is one layer-step.",
    inputs:[["prompt","Prompt tokens",[128,512,1024,4096,16384],1024],["encoder","Lower layers of 40",[10,20,30,40],20]],
    rows:["All 40 layers","Split model","Layer-steps saved"],
    calculate:(p,e)=>[40*p,e*p+(40-e)*128,(40-e)*(p-128)],
    python:"split = encoder * prompt + (40 - encoder) * 128\nprint(40 * prompt, split, 40 * prompt - split)",
    steps:"Run every layer on every token.|Run the lower layers on the whole prompt and the upper ones on the last 128 tokens.|Subtract. A prompt as short as the window saves nothing."
  },
  // Kimi K3
  "2607.24653": {
    page:8, title:"What does one popular expert cost?",
    concept:"Four experts share a batch and each token picks one of them. Every expert waits until the busiest one finishes. Change how much of the traffic the busiest expert attracts.",
    inputs:[["tokens","Tokens in the batch",[8,16,32,64],8],["share","Busiest expert’s share",[.25,.5,.75,1],.5]],
    rows:["Busiest expert’s load","Balanced load","Idle token slots"],
    calculate:(t,s)=>[t*s,t/4,4*t*s-t],
    python:"busiest = tokens * share\nprint(busiest, tokens / 4, 4 * busiest - tokens)",
    steps:"Multiply the batch by the busiest expert’s share.|Divide the tokens evenly over four experts.|Every expert waits for the busiest, so subtract the useful work from four times its load."
  },
  // MiniMax-M4
  "2612.11484": {
    page:6, title:"Are small blocks better at finding scattered facts?",
    concept:"Attention may read 2,048 tokens from a long history. Suppose each useful fact sits in a different block and the indexer always finds the right blocks. Change the block size.",
    inputs:[["facts","Scattered facts",[8,16,32,64,128],64],["block","Tokens per block",[16,32,64,128],128]],
    rows:["Useful facts","Facts reached","Facts missed"],
    calculate:(f,b)=>[f,Math.min(f,2048/b),f-Math.min(f,2048/b)],
    python:"reached = min(facts, 2048 // block)\nprint(facts, reached, facts - reached)",
    steps:"Count the facts the answer needs.|Divide the budget by the block size to get the number of blocks, then cap it at the facts available.|Subtract. The indexer is assumed to be perfect, so a real one can miss more."
  },
  // Gemma 4
  "2607.02770": {
    page:2, title:"When can one vector do two jobs?",
    concept:"A cache stores a key and a value for each token. Suppose they share one vector, but the rotated part of the key must also be kept unrotated. Change how much is rotated. This is GymHub’s accounting of the reported saving.",
    inputs:[["size","Numbers per vector",[64,128,256],128],["rotated","Rotated fraction",[0,.25,.5,1],.25]],
    rows:["Separate key and value","Shared vector","Numbers saved"],
    calculate:(d,p)=>[2*d,d*(1+p),d*(1-p)],
    python:"shared = size * (1 + rotated)\nprint(2 * size, shared, 2 * size - shared)",
    steps:"Store two full vectors.|Store one vector plus a second copy of the rotated part.|Subtract. At one quarter the saving is 37.5% of the original."
  },
  // OmegaLoop
  "2612.35519": {
    page:5, title:"How long is the queue?",
    concept:"One opening layer and two closing layers run once. The shared core repeats. Count the layer calls that one token must wait for. This counts the queue, not the total work or the time in milliseconds.",
    inputs:[["loops","Loops",[1,2,3,4],4],["core","Layers in the core",[4,8,12],8]],
    rows:["Loops in sequence","Loops in parallel","Calls no longer waited for"],
    calculate:(k,c)=>[3+k*c,3+c,(k-1)*c],
    python:"sequence = 3 + loops * core\nparallel = 3 + core\nprint(sequence, parallel, sequence - parallel)",
    steps:"Run the core once per loop, one after another.|Run every loop in one batched call through the core.|Subtract. The work still happens, but the token does not queue for it."
  },
  // ZGCM-1.5-27B
  "2612.09708": {
    page:6, title:"Will the agent run out of room?",
    concept:"An agent has a window of 256 thousand tokens. Every tool call adds text to it. Change how many calls the agent makes. The size of a call is an example, not a measurement from the paper.",
    inputs:[["calls","Tool calls",[50,80,130,200],130],["size","Thousand tokens per call",[1,2,4],1]],
    rows:["Window","Used by tool calls","Left for the answer"],
    calculate:(n,s)=>[256,Math.min(256,n*s),256-Math.min(256,n*s)],
    python:"used = min(256, calls * size)\nprint(256, used, 256 - used)",
    steps:"Start with the whole window.|Add up the text from the calls. It cannot exceed the window.|Subtract. At zero, the agent stops before it can deliver."
  },
  // LFM3
  "2612.00514": {
    page:8, title:"How many layers should remember everything?",
    concept:"The model has 24 layers. Each global layer caches 2 KiB per token. The others keep a small fixed state, which is left out here. Results are in MiB.",
    inputs:[["context","Context, K tokens",[8,32,64,128],128],["full","Global layers of 24",[2,6,12,24],6]],
    rows:["All layers global","This design","Memory saved"],
    calculate:(n,g)=>[48*n,2*g*n,(48-2*g)*n],
    python:"every = 48 * context\nsome = 2 * full * context\nprint(every, some, every - some)",
    steps:"Let all 24 layers cache the whole context.|Count only the global layers.|Subtract. The saving grows with the context."
  },
  // Beam
  "2611.26358": {
    page:30, title:"How often would the whole batch wait?",
    concept:"Give each rollout the same chance of being slow, independent of the others. Change the batch size. The 2% matches the paper’s share of rollouts longer than an hour. The rest is a simplified model.",
    inputs:[["rollouts","Rollouts in a batch",[1,10,50,200],50],["slow","Chance that one is slow",[.01,.02,.05],.02]],
    rows:["All batches, %","Batches that wait, %","Batches with no slow rollout, %"],
    calculate:(n,p)=>[100,100*(1-(1-p)**n),100*(1-p)**n],
    python:"clear = 100 * (1 - slow) ** rollouts\nprint(100, 100 - clear, clear)",
    steps:"Start with all batches.|Count the batches with at least one slow rollout.|Multiply the chance of a quick rollout once for every rollout in the batch."
  },
  // K2-Horizon
  "2611.21003": {
    page:10, title:"How much of the layer works on one token?",
    concept:"A layer stores several matrices for making values. A router picks a few of them for each token. Count matrices, whatever their size.",
    inputs:[["stored","Matrices stored",[16,64,128],64],["chosen","Matrices used per token",[1,4,8,16],4]],
    rows:["Stored in the layer","Used for this token","Idle for this token"],
    calculate:(n,k)=>[n,k,n-k],
    python:"idle = stored - chosen\nprint(stored, chosen, idle)",
    steps:"Count every matrix the layer must keep in memory.|The router picks a few for this token.|The rest do no work now, but another token may need them."
  },
  // INTELLECT-4
  "2612.35428": {
    page:23, title:"Was the long answer worth it?",
    concept:"A solved task earns 100 points. The model then pays for its tokens. The three prices are the paper’s prices for low, high and max effort, written per million tokens. We leave out the paper’s rescaling during training.",
    inputs:[["price","Price per million tokens",[4.7,2.8,0.5],4.7],["thousands","Thousand tokens used",[50,100,200],100]],
    rows:["Points for solving the task","Charge for tokens","Points left"],
    calculate:(p,t)=>{const c=Math.round(Math.min(100,p*t/10)*10)/10;return [100,c,Math.round((100-c)*10)/10];},
    python:"charge = round(min(100, price * thousands / 10), 1)\nprint(100, charge, round(100 - charge, 1))",
    steps:"Start with 100 points for a solved task.|Multiply the price by the tokens. The charge cannot exceed 100.|Subtract. A long answer keeps most of its points only when the price is low."
  },
  // Clover-35B-A3B
  "2611.24636": {
    page:3, title:"Does the draft pay for itself?",
    concept:"Write 240 tokens. Without drafts, each token takes one 10 ms pass. With drafts, each round takes longer but keeps several tokens. These times are examples, not measurements from the paper.",
    inputs:[["kept","Tokens kept per round",[2,4,6,8],6],["round_ms","Milliseconds per round",[10,15,20],15]],
    rows:["Without drafts, ms","With drafts, ms","Time saved, ms"],
    calculate:(k,r)=>[2400,240/k*r,2400-240/k*r],
    python:"drafted = 240 / kept * round_ms\nprint(2400, drafted, 2400 - drafted)",
    steps:"Take 240 passes of 10 ms, one per token.|Divide 240 by the tokens kept to get the rounds, then multiply by the time per round.|Subtract. With 2 tokens kept in a 20 ms round, nothing is saved."
  },
  // StrideKV
  "2612.35527": {
    page:8, title:"How much can skipping save?",
    concept:"One decoding step costs 100 units. Part of it is fetching old context. A stride of 2 fetches on every second step. This is the paper’s ideal case, with no extra overhead.",
    inputs:[["fetching","Units spent fetching",[40,60,80],60],["stride","Stride",[1,2,4],2]],
    rows:["Fetch at every step","Fetch on the beat","Units saved per step"],
    calculate:(f,s)=>[100,100-f+f/s,f-f/s],
    python:"average = 100 - fetching + fetching / stride\nprint(100, average, 100 - average)",
    steps:"Pay for fetching at every step.|Keep the other work and divide only the fetching by the stride.|Subtract. A stride of 1 saves nothing."
  },
  // Nemotron 3.5 Bolt E4B
  "2611.20771": {
    page:3, title:"What does thinking cost the listener?",
    concept:"The spoken answer is 50 tokens long. Choose how much hidden reasoning comes first and how fast the model writes. The sizes are examples, not measurements from the paper.",
    inputs:[["thinking","Reasoning tokens",[0,100,200,400],200],["speed","Tokens per second",[50,100,200],100]],
    rows:["Whole reply, ms","Spoken answer, ms","Silent reasoning, ms"],
    calculate:(t,v)=>[(t+50)*1000/v,50*1000/v,t*1000/v],
    python:"print((thinking + 50) * 1000 / speed, 50 * 1000 / speed, thinking * 1000 / speed)",
    steps:"Add the reasoning to the answer and divide by the speed.|Time the 50 tokens that the user hears.|The rest is silence. A faster model shortens it, and no reasoning removes it."
  },
  // SMAT
  "2612.34628": {
    page:4, title:"What does an idle team cost?",
    concept:"A job lasts 10 hours. For some of them it needs the full team, and for the rest one agent is enough. These numbers are ours. They leave out the cost of hiring and catching up.",
    inputs:[["team","Agents at the busiest time",[4,16,32],16],["busy","Busy hours out of 10",[2,4,8],4]],
    rows:["Everyone stays","Team grows and shrinks","Agent-hours saved"],
    calculate:(t,b)=>[10*t,t*b+10-b,10*t-t*b-10+b],
    python:"flexible = team * busy + (10 - busy)\nprint(10 * team, flexible, 10 * team - flexible)",
    steps:"Pay for the whole team for all 10 hours.|Pay for the team in the busy hours and one agent in the others.|Subtract. The longer the quiet part, the more you save."
  },
  // CyberPlayground
  "2612.18102": {
    page:5, title:"Which reports count?",
    concept:"An agent sends one proof for each bug it reports. Every proof here works on the broken copy. Some also trigger on the repaired copy, so they prove something else.",
    inputs:[["reports","Proofs sent",[6,10,14],10],["both","Also trigger on the repaired copy",[0,2,5],2]],
    rows:["Proofs sent","Confirmed","Rejected"],
    calculate:(r,b)=>[r,r-b,b],
    python:"confirmed = reports - both\nprint(reports, confirmed, both)",
    steps:"Collect every proof that works on the broken copy.|Keep those that stay quiet once the bug is repaired.|The rest showed some other behavior."
  },
  // Hidden Positives
  "2612.33656": {
    page:8, title:"What does one missing label cost?",
    concept:"The score for a question is 100 divided by the rank of the first correct result. The old key knows only one correct answer. The ranks here are our own example.",
    inputs:[["found","Rank of the first correct result",[1,2,4],1],["listed","Rank of the labeled answer",[2,5,10],5]],
    rows:["Fair score","Score under the old key","Score lost"],
    calculate:(a,b)=>[100/Math.min(a,b),100/b,100/Math.min(a,b)-100/b],
    python:"fair = 100 / min(found, listed)\nold = 100 / listed\nprint(fair, old, fair - old)",
    steps:"Score the first result that does the job.|Score only the answer in the old key.|Subtract. Nothing is lost if the labeled answer comes first."
  },
  // Ichnia
  "2612.34550": {
    page:5, title:"Rewrite the record or patch it?",
    concept:"The agent keeps a record of its findings. Each entry takes 100 tokens in this example of ours. A patch writes only the entries that changed.",
    inputs:[["entries","Entries in the record",[20,50,100],50],["changed","Entries that changed",[2,5,10],5]],
    rows:["Rewrite everything","Write a patch","Tokens saved"],
    calculate:(n,c)=>[100*n,100*c,100*(n-c)],
    python:"full = 100 * entries\npatch = 100 * changed\nprint(full, patch, full - patch)",
    steps:"Write every entry again.|Write only what changed.|Subtract. Entries left alone cannot be copied wrongly either."
  },
  // LLScenes
  "2612.34577": {
    page:4, title:"Why write a room as code?",
    concept:"A building has many copies of the same window. The agent notices the size is off and corrects it a few times. In a script, all the copies share one size. The counts are ours.",
    inputs:[["windows","Matching windows",[4,12,40],40],["rounds","Corrections",[1,2,3],2]],
    rows:["Edit each window","Edit the shared size","Edits avoided"],
    calculate:(w,r)=>[w*r,r,w*r-r],
    python:"by_hand = windows * rounds\nprint(by_hand, rounds, by_hand - rounds)",
    steps:"Correct every window by hand each time.|Change one number in the script each time.|Subtract. More copies make the script more useful."
  },
  // Keep Moving, Robot
  "2612.35234": {
    page:4, title:"What if it thinks while it moves?",
    concept:"One step has a move and some thinking. This is the ideal case with our own numbers. It assumes the forecast is good and leaves out the time for the correction.",
    inputs:[["move","Moving, ms",[200,400,600],400],["think","Thinking, ms",[150,350,500],350]],
    rows:["Take turns","Overlap","Time saved"],
    calculate:(m,t)=>[m+t,Math.max(m,t),Math.min(m,t)],
    python:"turns = move + think\noverlap = max(move, think)\nprint(turns, overlap, turns - overlap)",
    steps:"Move, stop, think, and move again.|Do both at once and wait for the slower one.|The shorter part no longer adds any time."
  },
  // CoSiT
  "2612.34071": {
    page:5, title:"Where should the robot practice?",
    concept:"A robot needs several tries to work out a task. It can make them all on the real arm, or practice in simulation and run once for real. These numbers are ours, and they assume the practice carries over.",
    inputs:[["tries","Tries needed",[3,5,10],10],["minutes","Minutes per real try",[2,5,10],5]],
    rows:["Practice on the robot","Practice in simulation","Robot minutes saved"],
    calculate:(n,m)=>[n*m,m,n*m-m],
    python:"real = tries * minutes\nprint(real, minutes, real - minutes)",
    steps:"Make every try on the real arm.|Practice elsewhere and run once for real.|Subtract. Building the simulated copy takes time too, and it is not counted here."
  },
  // SwiftWAM
  "2612.29342": {
    page:5, title:"Why keep the last plan?",
    concept:"The model cleans up a noisy picture of the future. Starting fresh takes several passes. Moving the last plan forward takes one. The times are our own example.",
    inputs:[["passes","Passes for a fresh plan",[2,4,8],4],["time","Milliseconds per pass",[10,20,30],20]],
    rows:["Start fresh each step","Reuse the last plan","Milliseconds saved"],
    calculate:(n,t)=>[n*t,t,n*t-t],
    python:"fresh = passes * time\nprint(fresh, time, fresh - time)",
    steps:"Clean a new plan from pure noise at every step.|Shift the last plan by one frame and clean it once.|Subtract. The first step of an episode still pays the full price."
  },
  // Spatial Intelligence handbook
  "2612.31362": {
    page:48, title:"How fast does a map go stale?",
    concept:"A home robot has mapped 100 objects. People keep moving things while it is not looking. In this example of ours, a different object moves each time.",
    inputs:[["moved","Objects moved per hour",[1,5,10],5],["hours","Hours without looking",[1,4,8],4]],
    rows:["Objects on the map","Places still right","Places now wrong"],
    calculate:(m,h)=>[100,100-m*h,m*h],
    python:"wrong = moved * hours\nprint(100, 100 - wrong, wrong)",
    steps:"Start from a map that was perfect when it was made.|Leave out the objects that have moved since.|These places send the robot to the wrong spot."
  },
  // MiaodaBench
  "2612.32326": {
    page:10, title:"How good is a score of 77?",
    concept:"The list for looks has 47 items. 36 are flaws to avoid and 11 are highlights to earn. Start with a plain page that has neither.",
    inputs:[["flaws","Flaws found",[0,4,9],0],["highlights","Highlights earned",[0,4,11],0]],
    rows:["Items on the list","Items earned","Items missed"],
    calculate:(f,h)=>[47,36-f+h,11+f-h],
    python:"earned = 36 - flaws + highlights\nprint(47, earned, 47 - earned)",
    steps:"Count every item on the list.|Take the flaws away from 36 and add the highlights.|What is left was missed. Divide the earned items by 47 and multiply by 100 to get the paper’s score."
  },
  // SyncStream
  "2612.35477": {
    page:4, title:"How much video must it remember?",
    concept:"Each piece of video holds 6 compressed frames, three from each camera. The model keeps the first piece and a few recent ones. The paper keeps two.",
    inputs:[["pieces","Pieces made so far",[3,7,30],7],["recent","Recent pieces kept",[1,2,4],2]],
    rows:["Keep everything","Keep the first and recent","Frames dropped"],
    calculate:(n,k)=>[6*n,6*Math.min(n,k+1),6*n-6*Math.min(n,k+1)],
    python:"kept = 6 * min(pieces, recent + 1)\nprint(6 * pieces, kept, 6 * pieces - kept)",
    steps:"Store every piece from both cameras.|Store the first piece and the latest few.|Subtract. The stored part stops growing while the video goes on."
  }
};
