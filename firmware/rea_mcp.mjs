// Owned, isolated MCP session. Uses the SDK shipped with the pinned REA package.
// Targets are analyzed, never executed. The Python wrapper validates the output.
import { createRequire } from 'node:module';
import { realpathSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
const [launcher, target, procedure, output] = process.argv.slice(2);
if (!launcher || !target || !procedure || !output) throw new Error('explicit launcher, target, procedure and new output required');
const require = createRequire(realpathSync(launcher));
const { Client } = require('@modelcontextprotocol/client');
const { StdioClientTransport } = require('@modelcontextprotocol/client/stdio');
const client = new Client({name:'vegarevive-offline-analysis',version:'0.10.0-dev'});
const transport = new StdioClientTransport({command:launcher,args:['mcp'],env:process.env,stderr:'pipe'});
transport.stderr.on('data', data => process.stderr.write(data));
const save = (name,value) => {
  const body=JSON.stringify(value,null,2)+'\n';
  if (Buffer.byteLength(body)>16*1024*1024) throw new Error('tool evidence exceeds16MiB budget');
  writeFileSync(join(output,name),body,{flag:'wx'});
};
const call = async (name,args) => {
  const result = await client.callTool({name,arguments:args},undefined,{timeout:240000});
  save(name+'.json',result);
  if (result.isError) throw new Error(name+' failed; retain tool evidence');
  return result;
};
let opened=false;
const close = async () => {
  try { await client.close(); }
  finally { await transport.close(); }
};
try {
  await client.connect(transport);
  const server=client.getServerVersion();
  if (server.name!=='rea' || server.version!=='6.7.0') throw new Error('REA MCP server version differs');
  const tools=(await client.listTools()).tools;
  save('MCP.json',{server,tools:tools.map(t=>({name:t.name,inputSchema:t.inputSchema}))});
  await call('open_binary',{path:target,provider_id:'ghidra'});opened=true;
  await call('analyze_function',{procedure});
  await call('procedure_assembly',{procedure});
  await call('procedure_callees',{procedure});
  const pseudo=await call('procedure_pseudo_code',{procedure});
  const evidence=pseudo.structuredContent;
  if (!evidence || evidence.operation!=='procedure_pseudo_code') throw new Error('typed pseudocode evidence absent');
  save('evidence.json',evidence);
} finally {
  if (opened) {
    try { await call('close_binary',{}); }
    finally { await close(); }
  } else await close();
}
