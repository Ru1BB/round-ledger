// Minimal, sequential, newline-delimited JSON-RPC over the local MCP process.
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';

export async function withReader(binary, config, env, visit) {
  const child = spawn(process.execPath, [binary, '--config', config], {
    env, stdio: ['pipe', 'pipe', 'inherit'], windowsHide: true,
  });
  const lines = createInterface({ input: child.stdout, crlfDelay: Infinity });
  const incoming = lines[Symbol.asyncIterator]();
  // The visitor also runs the CLI for each exported receipt between queries.
  const timeout = setTimeout(() => child.kill(), 180000);
  let seq = 0;

  function send(message) {
    child.stdin.write(JSON.stringify({ jsonrpc: '2.0', ...message }) + '\n');
  }
  async function request(method, params) {
    const id = ++seq;
    send({ id, method, params });
    for (;;) {
      const line = await incoming.next();
      if (line.done) throw new Error('MCP server stopped before replying');
      const response = JSON.parse(line.value);
      if (response.id !== id) continue;
      if (response.error) throw new Error(response.error.message);
      return response.result;
    }
  }
  try {
    await request('initialize', {
      protocolVersion: '2025-11-25', capabilities: {},
      clientInfo: { name: 'round-ledger-review', version: '1.0.0' },
    });
    send({ method: 'notifications/initialized' });
    return await visit(async (name, args) => {
      const reply = await request('tools/call', { name, arguments: args });
      if (reply.isError) throw new Error(reply.content[0].text);
      return reply.structuredContent ?? JSON.parse(reply.content[0].text);
    });
  } finally {
    clearTimeout(timeout);
    child.stdin.end();
    lines.close();
    child.kill();
  }
}
