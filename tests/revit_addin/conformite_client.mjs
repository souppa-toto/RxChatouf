import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { access, mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

// Aucun npm install : import du SDK existant, sans écriture dans node_modules.
const racine = path.dirname(fileURLToPath(import.meta.url));
const modules = process.argv[2];
const dotnet = process.argv[3] ?? process.env.CHATOUF_DOTNET ??
  path.join(process.env.LOCALAPPDATA ?? '', 'Microsoft', 'dotnet', 'dotnet.exe');
const dll = process.argv[4] ?? path.join(racine, 'Chatouf.Revit.FauxRevit', 'bin', 'Debug', 'net10.0', 'Chatouf.Revit.FauxRevit.dll');
let dossier, enfant, client, mauvaisClient, transport, mauvaisTransport;
let etape = 'arguments';
const verifier = (condition) => { if (!condition) throw new Error('Contrôle non satisfait.'); };
async function avecDelai(travail) {
  let timer;
  try {
    return await Promise.race([travail, new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error('Délai du contrôle dépassé.')), 10000);
    })]);
  } finally { clearTimeout(timer); }
}

try {
  if (!modules) throw new Error('Argument manquant.');
  etape = 'chargement du SDK MCP officiel';
  const base = path.join(path.resolve(modules), '@modelcontextprotocol/sdk/dist/esm/client');
  const { Client } = await import(pathToFileURL(path.join(base, 'index.js')).href);
  const { StreamableHTTPClientTransport } = await import(pathToFileURL(path.join(base, 'streamableHttp.js')).href);
  etape = 'présence de FauxRevit compilé et du SDK .NET';
  await access(dll);
  await access(dotnet);
  const reservation = net.createServer();
  reservation.listen(0, '127.0.0.1');
  await once(reservation, 'listening');
  const port = reservation.address().port;
  await new Promise((resolve, reject) => reservation.close(e => e ? reject(e) : resolve()));
  const essais = path.join(racine, 'bin', 'conformite');
  await mkdir(essais, { recursive: true });
  dossier = await mkdtemp(path.join(essais, 'essai-'));
  await writeFile(path.join(dossier, 'reglages.json'), JSON.stringify({ port, attente_revit_secondes: 30 }));
  etape = 'démarrage de FauxRevit';
  enfant = spawn(dotnet, [dll, dossier], {
    stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true,
    env: { ...process.env, DOTNET_CLI_TELEMETRY_OPTOUT: '1', DOTNET_NOLOGO: '1' }
  });
  // Ne jamais recopier stdout/stderr d'un processus dans un rapport de test.
  enfant.stderr.resume();
  await new Promise((resolve, reject) => {
    let sortie = '';
    const timer = setTimeout(() => terminer(new Error('Délai de démarrage.')), 10000);
    const lire = morceau => {
      sortie = (sortie + morceau.toString('utf8')).slice(-4096);
      if (sortie.includes(`PRET http://127.0.0.1:${port}/mcp`)) terminer();
    };
    const erreur = () => terminer(new Error('Processus indisponible.'));
    function terminer(e) {
      clearTimeout(timer);
      enfant.stdout.off('data', lire);
      enfant.off('error', erreur);
      enfant.off('exit', erreur);
      if (e) reject(e); else resolve();
    }
    enfant.stdout.on('data', lire);
    enfant.once('error', erreur);
    enfant.once('exit', erreur);
  });
  enfant.stdout.resume();
  const jeton = (await readFile(path.join(dossier, 'jeton.txt'), 'utf8')).trim();
  const url = new URL(`http://127.0.0.1:${port}/mcp`);
  transport = new StreamableHTTPClientTransport(url, { requestInit: { headers: { Authorization: `Bearer ${jeton}` } } });
  client = new Client({ name: 'controle-chatouf-revit', version: '1.0.0' }, { capabilities: {} });
  client.onerror = () => {};
  etape = 'connexion MCP';
  await avecDelai(client.connect(transport));
  verifier(client.getServerVersion()?.name === 'chatouf-revit');
  console.log('OK : connexion avec le client MCP officiel.');
  etape = 'liste des outils';
  const liste = await avecDelai(client.listTools());
  verifier(liste.tools.length === 1 && liste.tools[0].name === 'lire_contexte');
  verifier(liste.tools[0].annotations?.readOnlyHint === true && liste.tools[0].annotations?.destructiveHint === false);
  verifier(liste.tools[0].inputSchema.type === 'object' && Object.keys(liste.tools[0].inputSchema.properties ?? {}).length === 0);
  console.log('OK : un seul outil, lire_contexte, annoncé en lecture seule.');
  etape = 'appel de lire_contexte';
  const resultat = await avecDelai(client.callTool({ name: 'lire_contexte', arguments: {} }));
  verifier(resultat.isError === false && resultat.content?.length === 1 && resultat.content[0].type === 'text');
  const contexte = JSON.parse(resultat.content[0].text);
  verifier(contexte.revit.version === 'FAUX' && contexte.document.titre === 'Maquette fictive');
  verifier(contexte.famille_pli.elements[0].famille === 'PLI DE DALLE');
  console.log('OK : lecture du faux contexte.');
  etape = 'refus du mauvais jeton';
  let refus401 = false, refuse = false;
  mauvaisTransport = new StreamableHTTPClientTransport(url, {
    requestInit: { headers: { Authorization: `Bearer ${randomBytes(32).toString('base64url')}` } },
    fetch: async (input, init) => {
      const reponse = await fetch(input, init);
      if (reponse.status === 401) refus401 = true;
      return reponse;
    }
  });
  mauvaisClient = new Client({ name: 'controle-refus', version: '1.0.0' }, { capabilities: {} });
  mauvaisClient.onerror = () => {};
  try { await avecDelai(mauvaisClient.connect(mauvaisTransport)); } catch { refuse = true; }
  verifier(refuse && refus401);
  console.log('OK : connexion avec un mauvais jeton refusée (401).');
  etape = 'réponses 401 garanties';
  for (const taille of [40, 4000, 200000, 1000000]) {
    for (let essai = 0; essai < 40; essai++) {
      const reponse = await fetch(url, {
        method: 'POST', signal: AbortSignal.timeout(10000),
        headers: { Authorization: `Bearer ${randomBytes(32).toString('base64url')}`, 'Content-Type': 'application/json' },
        body: 'x'.repeat(taille)
      });
      const corpsReponse = await reponse.text();
      verifier(reponse.status === 401 && corpsReponse.length > 0);
    }
    console.log(`OK : 40 réponses 401 complètes pour ${taille} octets.`);
  }
  etape = 'corps de 2 Mio refusé sans perte de réponse';
  for (let essai = 0; essai < 20; essai++) {
    const tropGrand = await fetch(url, {
      method: 'POST', signal: AbortSignal.timeout(10000),
      headers: { Authorization: `Bearer ${jeton}`, 'Content-Type': 'application/json', 'Content-Length': String(2 * 1024 * 1024) },
      body: 'x'.repeat(2 * 1024 * 1024)
    });
    const refusComplet = await tropGrand.text();
    verifier(tropGrand.status === 413 && refusComplet.length > 0);
  }
  console.log('OK : 20 réponses 413 complètes pour un corps envoyé de 2 Mio.');
  etape = 'noms exacts dans le texte brut';
  verifier(resultat.content[0].text.includes('EC_DALLE_DAP_16+5+2'));
  verifier(resultat.content[0].text.includes('Coulé en place'));
  console.log('OK : signes plus et accents conservés dans le texte brut.');
  etape = 'absence du jeton dans le journal';
  verifier(!(await readFile(path.join(dossier, 'journal.log'), 'utf8')).includes(jeton));
  console.log('OK : jeton absent du journal.');
} catch {
  process.exitCode = 1;
  console.error(`ÉCHEC : ${etape}. Aucun jeton ni détail de requête affiché.`);
  console.error('Usage : node conformite_client.mjs <node_modules de Chatouf> [dotnet.exe] [FauxRevit.dll]');
} finally {
  try { await mauvaisClient?.close(); } catch {}
  try { await mauvaisTransport?.close(); } catch {}
  try { await client?.close(); } catch {}
  try { await transport?.close(); } catch {}
  if (enfant?.pid && enfant.exitCode === null && enfant.signalCode === null) {
    const fin = new Promise(resolve => enfant.once('exit', resolve));
    enfant.stdin.on('error', () => {});
    enfant.stdin.end('\n');
    let timer;
    const force = new Promise(resolve => { timer = setTimeout(() => { enfant.kill(); resolve(); }, 3000); });
    await Promise.race([fin, force]);
    clearTimeout(timer);
    if (enfant.exitCode === null && enfant.signalCode === null) await fin;
  }
  if (dossier) {
    // Ce chemin provient exclusivement de mkdtemp sous tests/revit_addin/bin.
    const parent = path.resolve(racine, 'bin', 'conformite') + path.sep;
    if (path.resolve(dossier).startsWith(parent)) {
      try { await rm(dossier, { recursive: true, force: true }); }
      catch { process.exitCode = 1; console.error('ÉCHEC : nettoyage du dossier de test.'); }
    }
  }
}
