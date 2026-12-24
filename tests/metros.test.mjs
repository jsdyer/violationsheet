import assert from 'node:assert/strict';
import test from 'node:test';
import {readFileSync} from 'node:fs';
import {observation,range,download} from '../web/metros/model.mjs';
const read=name=>JSON.parse(readFileSync(new URL('../web/data/'+name,import.meta.url)));
const first=read('metros.json').editions[0];
const {areas}=read(first.file);
test('2025 national headlines use the specified non-overlapping codes',()=>{
  const canada=areas['1'].series;
  const motor=observation(canada['69'],2025),shop=observation(canada['79'],2025);
  assert.equal(motor.count,83652);assert.equal(Math.round(motor.delta),-16);
  assert.equal(shop.count,208941);assert.equal(Math.round(shop.delta),11);
  assert.equal(observation(canada['75'],2025).count,1493);
});
test('gaps, explicit zero, no usable prior rate',()=>{
  assert.equal(observation(areas['52'].series['69'],2020).rate,null);
  assert.equal(observation(areas['52'].series['69'],2021).delta,null);
  const r=observation({2022:[0,0],2023:[0,0]},2023);
  assert.equal(r.rate,0);assert.equal(r.delta,null);
});
test('arbitrary periods and exported status flags',()=>{
  assert.deepEqual(range(1998,2000,5),[1998,1999,2000]);
  assert.equal(range(1998,2025,5).length,5);
  assert.equal(range(1998,2025,0).length,28);
  const rows=[{label:'Area, New',points:[observation(areas['52'].series['44'],2018)]}];
  assert.ok(download(rows,'44','file','2026').includes('".."'));
});
