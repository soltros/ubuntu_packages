// Deterministic simulation of the TV page with no real network or account.
const assert = require('node:assert/strict');
const vm = require('node:vm');
const script = require('node:fs').readFileSync(__dirname+'/../sources/yt-tv/sponsor.js', 'utf8');
let saved, tick, keyboard;
const video = {currentTime:12, duration:180, clientWidth:900, readyState:4, isConnected:true};
const nodes = [];
function element(tag) {
    const node = {tag, style:{}, append(){}, attachShadow(){return element('root')},
        focus(){}, click(){this.onclick()}, close(){this.open=false}, showModal(){this.open=true}};
    nodes.push(node);
    return node;
}
const context = {URL, location:{origin:'https://www.youtube.com',pathname:'/tv',
    href:'https://www.youtube.com/tv', hash:'#/watch?v=abcdefghijk'},
    document:{body:element('body'),createElement:element,querySelector:()=>null,querySelectorAll:()=>[video]},
    localStorage:{getItem:()=>saved,setItem:(key,v)=>saved=v},setInterval:fn=>tick=fn,
    setTimeout(){},clearTimeout(){},window:{addEventListener:(n,fn)=>keyboard=fn}};
vm.runInNewContext('('+script+')(true)',context);
const app=context.__soltrosTV;
assert(nodes.find(n=>n.tag==='dialog').open);
nodes.find(n=>n.textContent==='Done').click();
assert.equal(app.poll(false).video,'abcdefghijk');
app.load('abcdefghijk',[[10,20,'sponsor'],[30,40,'intro'],[50,60,'interaction']]);
tick(); assert.equal(video.currentTime,20);
keyboard({key:'u',preventDefault(){},stopImmediatePropagation(){}});
tick(); assert.equal(video.currentTime,12);
video.currentTime=32; tick(); assert.equal(video.currentTime,32);
const boxes=nodes.filter(n=>n.tag==='input');
boxes[4].checked=true; boxes[4].onchange();
assert(JSON.parse(saved).intro);
tick(); assert.equal(video.currentTime,40);
video.currentTime=51; tick(); assert.equal(video.currentTime,60);
context.location.hash='#/watch?v=ZYXWVUTSRQP';
app.load('abcdefghijk',[[50,70,'sponsor']]);
tick(); assert.equal(video.currentTime,60);
assert(app.poll(false).need);
boxes[0].checked=false; boxes[0].onchange();
assert.equal(app.poll(false).video,null);
console.log('SponsorBlock defaults, settings, Undo, disable and stale-video checks passed');
