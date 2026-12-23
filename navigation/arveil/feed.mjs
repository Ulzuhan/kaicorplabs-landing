// Distribution baseline: Ulzuhan/arveil, clients-v0.1.0-beta.7, BUILD-android.json.
// SHA-256: 49e11772ad4915ddeef1fd163310cfbd327bf6200be45e7be0d6f1af5b86223a. Review this pin with the client release owner.
import {createPublicKey,verify} from "node:crypto";
import {readFileSync} from "node:fs";

const key=createPublicKey({format:"jwk",key:{
  kty:"OKP",crv:"Ed25519",x:"UpQxOMiqgKJENUf5ltvdI8xen0gzNo0hHCHj6iUcQrI",
}});
const prefix=Buffer.from("arveil-client-updates-v1\n");
const week=7*24*60*60*1000;
function decode(value) {
  if(typeof value!=="string") throw Error("Missing Arveil field");
  const bytes=Buffer.from(value,"base64");
  if(bytes.toString("base64")!==value) throw Error("Expected base64 in Arveil feed");
  return bytes;
}
export function announcement(wire) {
  if(Buffer.byteLength(wire)>65536) throw Error("Oversized Arveil feed");
  const envelope=JSON.parse(wire);
  const message=decode(envelope.payload);
  const signature=decode(envelope.signature);
  if(envelope.schema!==1 || signature.length!==64 ||
     !verify(null,Buffer.concat([prefix,message]),key,signature)) {
    throw Error("Unverified Arveil announcement");
  }
  const data=JSON.parse(message);
  if(data.schema!==1 || data.channel!=="beta" ||
     !Number.isSafeInteger(data.sequence) || data.sequence<9 ||
     typeof data.expires!=="string" ||
     !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|\+00:00)$/.test(data.expires) ||
     !Number.isFinite(Date.parse(data.expires))) {
    throw Error("Invalid Arveil beta metadata");
  }
  return data;
}

// Separate the time-dependent check from reproducible static rendering.
export function requireFresh(data,previous,now=Date.now()) {
  if(previous && data.sequence<=previous.sequence) throw Error("The beta sequence must increase");
  if(Date.parse(data.expires)-now<=week)
    throw Error("Arveil beta "+data.sequence+" expires "+data.expires+" (more than 7 days required)");
}

if(import.meta.main) {
  const wire=readFileSync(new URL("../../arveil/updates/clients-beta.json",import.meta.url));
  const current=announcement(wire);
  const base=process.argv[2] && readFileSync(process.argv[2]);
  if(base && wire.equals(base)) {
    // Unrelated changes remain publishable while the client owner renews the feed.
    try { requireFresh(current); }
    catch(error) { console.warn("::warning::"+error.message); }
  } else {
    requireFresh(current,base && announcement(base));
    console.log("Arveil beta "+current.sequence+" verified, expires "+current.expires);
  }
}
