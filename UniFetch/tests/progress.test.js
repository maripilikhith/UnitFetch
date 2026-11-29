import test from 'node:test';
import assert from 'node:assert/strict';
import {downloadDetails,timeLeft} from '../utils/format-utils.js';
test('complete download details show the combined total, remaining bytes, speed and ETA',()=>{
 const result=downloadDetails({status:'downloading',bytes:50*1048576,totalBytes:200*1048576,progress:25,speed:3*1048576,eta:50});
 assert.deepEqual(result,{progress:25,percent:'25% downloaded',size:'50.0 MB / 200.0 MB',remaining:'150.0 MB',speed:'3.0 MB/s',eta:'50 sec'});
});
test('unknown source size does not invent a percentage or time remaining',()=>{
 const result=downloadDetails({status:'downloading',bytes:12});assert.equal(result.progress,null);assert.equal(result.remaining,'Unknown');assert.equal(result.eta,'Calculating…');assert.match(result.size,/total unknown/);
});
test('estimates are marked and merging clears stale network speed and ETA',()=>{
 assert.equal(downloadDetails({bytes:10,totalBytes:100,progress:10,totalEstimated:true}).percent,'~10% downloaded');
 const result=downloadDetails({status:'processing',bytes:100,totalBytes:100,speed:20,eta:40});
 assert.equal(result.percent,'Download finished');assert.equal(result.eta,'Combining…');assert.equal(result.speed,'—');assert.equal(result.remaining,'0 B');
});
test('ETA stays readable across duration boundaries',()=>{assert.equal(timeLeft(0),'Finishing…');assert.equal(timeLeft(61),'2 min');assert.equal(timeLeft(3660),'1 hr 1 min');assert.equal(timeLeft(null),'Calculating…');});
