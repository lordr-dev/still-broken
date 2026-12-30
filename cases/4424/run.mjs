import { readFileSync } from "node:fs";
const { instance } = await WebAssembly.instantiate(readFileSync("out.wasm"), {});
const e = instance.exports;
e.__wasm_call_ctors?.();
console.log(`wasm ${e.t_field(0)} ${e.t_field(1)} ${e.t_field(31)}`);
