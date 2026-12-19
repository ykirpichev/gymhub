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
    page:3, title:"Which video interval wins?",
    concept:"A logit is a score before normalization. Two units have start scores [2, S] and end scores [E, 0]. An event must end at or after its start.",
    inputs:[["s","Start at 2",[1,3,5,7],5],["e","End at 1",[0,2,4,6],4]],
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
    steps:"Start with the trajectory advantage.|Keep the full signal for the agent.|Multiply by λ for the reviewed prediction. The weight can shrink the signal or turn it off."
  },
  // Echo-RoboWorld
  "2612.18985": {
    page:6, title:"How does the motion gate change a feature?",
    concept:"A residual adds a correction to a feature. Use starting position 3 and a one-dimensional motion encoder that returns the displacement unchanged.",
    inputs:[["position","New position",[0,1,3,5,7],7],["gate","Gate",[0,.25,.5,.75,1],.5]],
    rows:["Displacement","Gated correction"],
    calculate:(x,g)=>[x-3,(x-3)*g],
    python:"delta = position - 3\nprint(delta, gate * delta)",
    steps:"Subtract the starting position.|Pass the displacement through the identity encoder.|Scale by the gate. A closed gate removes even a large displacement."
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
    steps:"Subtract the old noise level from the new one.|Multiply by velocity to get the signed change.|Add it to the latent. Lowering the noise reverses the sign of the velocity term."
  },
  // Fish Realtime
  "2612.21664": {
    page:6, title:"Do shorter turns make a shorter call?",
    concept:"Per-turn and per-call costs answer different questions. Compare a call with four 100-token reasoning turns to one with a different speaking pattern.",
    inputs:[["turns","Turns",[3,4,5,6,8,10],6],["tokens","Tokens per turn",[25,50,75,100],75]],
    rows:["Original call tokens","Revised call tokens"],
    calculate:(n,t)=>[400,n*t],
    python:"print(4 * 100, turns * tokens)",
    steps:"Multiply the original turns by their length.|Repeat for the new call.|Compare totals. More turns can offset cheaper reasoning within each turn."
  },
  // FLEx
  "2612.21487": {
    page:4, title:"Can failure history reverse a token preference?",
    concept:"A logit ranks a possible next token. Token A scores 4 on the clean prompt. Token B scores 3 on both prompts.",
    inputs:[["failed","A after failure",[0,2,4,6,8],6],["weight","Contrast λ",[0,.25,.5,1,2],.5]],
    rows:["A before contrast","A after contrast","B after contrast"],
    calculate:(f,w)=>[4,4+w*(4-f),3],
    python:"adjusted = 4 + weight * (4 - failed)\nprint(4, adjusted, 3)",
    steps:"Subtract the failure-conditioned logit from the clean logit.|Scale this difference by λ and add it to the clean score.|Compare against B. Contrast penalizes A when the failed history favors it."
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
    steps:"Give the setup edit the remaining weight.|Add the weighted repair prediction.|Compare with 6. Only the first edit runs before the planner gets new evidence."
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
    steps:"Divide teacher probability by rollout probability.|Take the natural logarithm.|On success, clip a negative update to zero. On failure, preserve the signed signal."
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
    steps:"Start with the student prediction.|Multiply the correction by the mask before adding it.|Hold the resulting target fixed during the update. A zero mask protects this position."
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
    steps:"Subtract the starting latency from the patched latency.|Divide by the starting latency and convert to percent.|Reverse the sign to reward lower latency."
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
    steps:"Divide each solved count by ten.|Express the rates as percentages.|Subtract the changed rate from the stable rate. A negative drop means the changed branch solved more."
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
    steps:"Convert the angle to radians.|Multiply radius by cosine and sine to obtain x and y.|Check the distance from the hinge. Rotation preserves the radius."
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
    steps:"Add all log scores and divide by the full count.|Mask silent units from both numerator and denominator.|Compare averages. Easy silence can raise the unmasked score with identical speech."
  }
};
