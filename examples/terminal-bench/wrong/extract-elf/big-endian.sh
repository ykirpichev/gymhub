#!/bin/bash
# Wrong answer (GymHub, not upstream): load .text, .data and .rodata as 4-byte words, but read each word
# big-endian. The addresses are right; almost every value is byte-swapped, so the values don't match.
cd /app
cat > extract.js <<'JS'
const fs = require('fs');
const buf = fs.readFileSync(process.argv[2]);
const is64 = buf[4] === 2;
const shoff = Number(is64 ? buf.readBigUInt64LE(0x28) : buf.readUInt32LE(0x20));
const shentsize = buf.readUInt16LE(is64 ? 0x3a : 0x2e);
const shnum = buf.readUInt16LE(is64 ? 0x3c : 0x30);
const shstrndx = buf.readUInt16LE(is64 ? 0x3e : 0x32);
function section(i) {
  const o = shoff + i * shentsize;
  return is64
    ? { name: buf.readUInt32LE(o), addr: Number(buf.readBigUInt64LE(o + 0x10)),
        offset: Number(buf.readBigUInt64LE(o + 0x18)), size: Number(buf.readBigUInt64LE(o + 0x20)) }
    : { name: buf.readUInt32LE(o), addr: buf.readUInt32LE(o + 0x0c),
        offset: buf.readUInt32LE(o + 0x10), size: buf.readUInt32LE(o + 0x14) };
}
const names = section(shstrndx);
function nameOf(s) {
  let end = names.offset + s.name;
  while (buf[end] !== 0) end++;
  return buf.toString('latin1', names.offset + s.name, end);
}
const memory = {};
for (let i = 0; i < shnum; i++) {
  const s = section(i);
  if (!['.text', '.data', '.rodata'].includes(nameOf(s))) continue;
  for (let j = 0; j + 4 <= s.size; j += 4) memory[s.addr + j] = buf.readUInt32BE(s.offset + j);
}
console.log(JSON.stringify(memory));
JS
