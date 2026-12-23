import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {announcement,requireFresh} from "./arveil/feed.mjs";

test("verify the distributed beta feed before using its download links",()=>{
  const wire=readFileSync(new URL("../arveil/updates/clients-beta.json",import.meta.url));
  const current=announcement(wire);
  assert.equal(current.channel,"beta");
  assert.ok(current.platforms["android-arm64"].url && current.platforms["macos-arm64"].url);
  const envelope=JSON.parse(wire);
  envelope.payload=Buffer.from(JSON.stringify({...current,sequence:current.sequence+1})).toString("base64");
  assert.throws(()=>announcement(JSON.stringify(envelope)),/Unverified/);
});
test("renewal requires an increasing sequence and more than seven days",()=>{
  const fresh={sequence:10,expires:"2027-01-08T00:00:00Z"};
  const boundary=Date.parse("2027-01-01T00:00:00Z");
  assert.doesNotThrow(()=>requireFresh(fresh,{sequence:9},boundary-1));
  for(const seq of [10,11]) assert.throws(()=>requireFresh(fresh,{sequence:seq},boundary-1),/increase/);
  for(const time of [boundary,boundary+1,Date.parse("2027-01-09T00:00:00Z")])
    assert.throws(()=>requireFresh(fresh,{sequence:9},time),/7 days/);
});
