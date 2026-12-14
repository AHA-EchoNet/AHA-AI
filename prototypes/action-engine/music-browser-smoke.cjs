const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs/promises');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium, webkit } = require('playwright');

test('Music Studio browser acceptance: ' + process.env.AHA_BROWSER, { timeout: 240000 }, async () => {
  const server = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://localhost');
      const name = url.pathname.slice(1);
      if (!/^[a-z0-9-]+\.(html|mjs)$/.test(name)) {
        res.writeHead(404); res.end(); return;
      }
      const content = await fs.readFile(path.join(__dirname, name));
      res.writeHead(200, {'Content-Type':name.endsWith('.mjs')?'text/javascript; charset=utf-8':'text/html; charset=utf-8'});
      res.end(content);
    } catch { res.writeHead(404); res.end(); }
  });
  await new Promise((resolve, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', resolve); });
  let browser;
  try {
    const engine = process.env.AHA_BROWSER === 'webkit' ? webkit : chromium;
    browser = await engine.launch({headless:true});
    const context = await browser.newContext({
      viewport:{width:1024,height:768},
      hasTouch:process.env.AHA_BROWSER==='webkit',
      isMobile:process.env.AHA_BROWSER==='webkit',
      acceptDownloads:true
    });
    const page = await context.newPage();
    const errors=[];
    page.on('pageerror', error=>errors.push(error.message));
    page.setDefaultTimeout(15000);
    const waitText = (selector, expected) => page.waitForFunction(({selector,expected})=>document.querySelector(selector)?.textContent.includes(expected),{selector,expected});
    const propose = async text => {
      await page.locator('#command').fill(text);
      await page.locator('#form button[type=submit]').click();
      await page.waitForFunction(()=>!document.querySelector('#apply').disabled);
    };
    const apply = async () => {
      await page.locator('#apply').click();
      await waitText('#status','Endringen er gjennomført');
    };
    if(process.env.AHA_PREVIEW_FILE){
      // Block remote HTTP(S) requests before opening the self-contained local file.
      // WebKit can reject file navigation when offline emulation is enabled beforehand.
      const remoteRequests=[];
      await context.route(new RegExp('^https?:'), route=>{
        remoteRequests.push(route.request().url());
        return route.abort();
      });
      if(process.env.AHA_BROWSER!=='webkit')await context.setOffline(true);
      await page.goto(pathToFileURL(path.resolve(process.env.AHA_PREVIEW_FILE)).href);
      await context.setOffline(true);
      page.on('request',request=>{if(/^https?:/.test(request.url()))remoteRequests.push(request.url());});
      context.__ahaRemoteRequests=remoteRequests;
    }else{
      await page.goto('http://127.0.0.1:'+server.address().port+'/music-demo.html');
    }
    await waitText('#tempo','124 BPM');
    const workspace=async name=>{
      await page.locator('[data-view="'+name+'"]').click();
      assert.equal(await page.locator('[data-workspace="'+name+'"]').isVisible(),true);
      assert.equal(await page.locator('[data-workspace]:not([hidden])').count(),1);
      assert.equal(await page.locator('#play').isVisible(),true);
    };
    for(const view of ['mix','synth','automation','piano','academy','arrangement'])await workspace(view);
    await page.locator('#assistant-toggle').click();
    assert.equal(await page.locator('#assistant-panel').isVisible(),false);
    await page.locator('#assistant-toggle').click();
    assert.equal(await page.locator('#assistant-panel').isVisible(),true);
    // RC28: real project context through the shared mentor gateway.
    await page.locator('#mentor-check').click();
    assert.equal(await page.locator('#mentor-result [data-mentor-stage]').count(),6);
    assert.equal(await page.locator('[data-mentor-next="length"]').count(),1);
    await page.locator('[data-mentor-next="length"]').getByRole('button',{name:'Forhåndsvis forslag'}).click();
    await waitText('#preview','8');
    await waitText('#bars','1 takter');
    await apply();
    await waitText('#bars','8 takter');
    await waitText('#mentor-result','Prosjektet er endret');
    await page.locator('#mentor-check').click();
    assert.equal(await page.locator('[data-mentor-next="harmony"]').count(),1);
    await page.locator('#history-undo').click();
    await waitText('#bars','1 takter');
    await page.locator('#mentor-goal').selectOption('mix');
    await page.locator('#mentor-check').click();
    assert.equal(await page.locator('[data-mentor-next="measure"]').count(),1);
    await workspace('academy');
    await page.locator('#learning-consent').check();
    await page.locator('#learning-level').selectOption('advanced');
    await page.locator('#mentor-check').click();
    await waitText('#mentor-result','Personlig forklaringsnivå');
    await page.locator('#learning-consent').uncheck();
    await page.locator('#mentor-check').click();
    await waitText('#mentor-result','Standard veiledning');
    await workspace('arrangement');
    await propose('Sett tempoet til 120 BPM');
    assert.equal(await page.locator('#tempo').textContent(),'124 BPM');
    await apply();
    await waitText('#tempo','120 BPM');
    await page.locator('#undo').click();
    await waitText('#tempo','124 BPM');

    // RC27: redo and multiple undo steps, then branch with a new edit.
    await page.locator('#history-redo').click();
    await waitText('#tempo','120 BPM');
    await propose('Sett tempoet til 126 BPM');
    await apply();
    await page.locator('#history-undo').click();
    await waitText('#tempo','120 BPM');
    await page.locator('#history-undo').click();
    await waitText('#tempo','124 BPM');
    await page.locator('#history-redo').click();
    await waitText('#tempo','120 BPM');
    await page.locator('#history-undo').click();
    await waitText('#tempo','124 BPM');

    const drum = page.locator('#tracks .steps button[data-step="2"]').first();
    assert.equal(await drum.getAttribute('aria-pressed'),'false');
    await drum.click();
    await apply();
    assert.equal(await drum.getAttribute('aria-pressed'),'true');

    await propose('Lag basslinje i A moll');
    await apply();
    await workspace('piano');
    assert.ok(await page.locator('#piano button.piano-cell').count()>0);
    await workspace('academy');
    await page.locator('#lesson').selectOption('bassline');
    await page.locator('#lesson-check').click();
    await waitText('#lesson-result','Kriteriet er oppfylt');

    await page.locator('#creative-style').selectOption('melankolsk');
    await page.locator('#creative-propose').click();
    await page.waitForFunction(()=>!document.querySelector('#apply').disabled);
    await apply();
    await waitText('#bars','8 takter');
    await page.locator('#undo').click();
    await waitText('#bars','1 takter');

    // RC16: read-only project evidence, atomic proposal and undo.
    await page.locator('#analyze-project').click();
    assert.equal(await page.locator('#production-analysis [data-goal]').count(),6);
    assert.equal(await page.locator('#apply').isDisabled(),true);
    await workspace('mix');
    const bassGain=page.locator('[data-channel="bass"] [data-mix="gain"]');
    const originalBass=Number(await bassGain.inputValue());
    await page.locator('[data-goal="bass-balance"] button').click();
    assert.equal(Number(await bassGain.inputValue()),originalBass,'analysis and preview must not mutate active project');
    await waitText('#preview','Konkrete endringer');
    await apply();
    assert.equal(Number(await bassGain.inputValue()),originalBass-3);
    await waitText('#production-analysis','Analyser på nytt');
    await page.locator('#undo').click();
    assert.equal(Number(await bassGain.inputValue()),originalBass);
    // RC13 direct controls and solo exported through the same engine.
    await workspace('mix');
    const kickChannel=page.locator('[data-channel="kick"]');
    const gain=kickChannel.locator('[data-mix="gain"]');
    await gain.fill('-24');
    await gain.dispatchEvent('change');
    await page.waitForFunction(()=>document.querySelector('[data-channel="kick"] [data-mix="gain"]').value==='-24');
    await page.locator('#undo').click();
    await page.waitForFunction(()=>document.querySelector('[data-channel="kick"] [data-mix="gain"]').value==='-12');
    await kickChannel.locator('[data-mix="solo"]').click();
    assert.equal(await kickChannel.locator('[data-mix="solo"]').getAttribute('aria-pressed'),'true');
    assert.equal(await page.locator('[data-channel="snare"]').evaluate(e=>e.classList.contains('inaudible')),true);
    const soloPromise=page.waitForEvent('download');
    await page.locator('#midi').click();
    const soloBytes=await fs.readFile(await (await soloPromise).path());
    assert.equal(soloBytes.readUInt16BE(10),2,'MIDI must contain conductor and solo instrument only');
    await page.locator('#play').click();
    await waitText('#status','Avspilling startet');
    await page.waitForFunction(()=>Number(document.querySelector('[data-meter="kick"]').getAttribute('aria-valuenow'))>-60);
    assert.equal(await page.locator('[data-meter="snare"]').getAttribute('aria-valuenow'),'-60');
    // RC14: live fader and EQ update without stopping the transport.
    await page.waitForFunction(()=>Number(document.querySelector('#master-meter').getAttribute('aria-valuenow'))>-60);
    const liveGain=kickChannel.locator('[data-mix="gain"]');
    await liveGain.fill('-24');
    await liveGain.dispatchEvent('change');
    assert.equal(await page.locator('#stop').isEnabled(),true);
    assert.equal(await page.locator('#play').isDisabled(),true);
    const eqSlider=kickChannel.locator('[data-mix="lowDb"]');
    await eqSlider.fill('6');
    await eqSlider.dispatchEvent('change');
    assert.equal(await page.locator('#stop').isEnabled(),true);
    assert.equal(await eqSlider.inputValue(),'6');
    await kickChannel.locator('[data-mix="mute"]').click();
    await page.waitForFunction(()=>Number(document.querySelector('[data-meter="kick"]').getAttribute('aria-valuenow'))===-60);
    assert.equal(await page.locator('#stop').isEnabled(),true);
    await kickChannel.locator('[data-mix="mute"]').click();
    await page.waitForFunction(()=>Number(document.querySelector('[data-meter="kick"]').getAttribute('aria-valuenow'))>-60);
    await liveGain.fill('-12');
    await liveGain.dispatchEvent('change');
    await eqSlider.fill('0');
    await eqSlider.dispatchEvent('change');
    assert.equal(await page.locator('#stop').isEnabled(),true);
    await page.locator('#stop').click();
    await kickChannel.locator('[data-mix="solo"]').click();
    assert.equal(await kickChannel.locator('[data-mix="solo"]').getAttribute('aria-pressed'),'false');
    await kickChannel.locator('[data-mix="mute"]').click();
    assert.equal(await kickChannel.locator('[data-mix="mute"]').getAttribute('aria-pressed'),'true');
    await kickChannel.locator('[data-mix="mute"]').click();
    assert.equal(await kickChannel.locator('[data-mix="mute"]').getAttribute('aria-pressed'),'false');
    await workspace('arrangement');
    await page.locator('#play').click();
    await waitText('#status','Avspilling startet');
    await page.waitForFunction(()=>!!document.querySelector('#tracks .now'));
    await page.locator('#stop').click();
    await waitText('#status','Avspilling stoppet');

    const midiPromise=page.waitForEvent('download');
    await page.locator('#midi').click();
    const midi=await midiPromise;
    const midiBytes=await fs.readFile(await midi.path());
    assert.equal(midiBytes.toString('ascii',0,4),'MThd');
    assert.ok(midiBytes.length>22);

    const wavPromise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#wav').click();
    const wav=await wavPromise;
    const wavBytes=await fs.readFile(await wav.path());
    assert.equal(wavBytes.toString('ascii',0,4),'RIFF');
    assert.equal(wavBytes.toString('ascii',8,12),'WAVE');
    assert.equal(wavBytes.readUInt16LE(22),2);
    assert.equal(wavBytes.readUInt32LE(24),44100);
    assert.equal(wavBytes.readUInt16LE(34),16);
    assert.ok(wavBytes.length>44);
    assert.ok(wavBytes.subarray(44).some(byte=>byte!==0),'WAV contains audible sample data');
    // RC17: analyze real pre-PCM audio without changing the active project.
    const analyzeAudio=async()=>{
      await page.locator('#analyze-audio').click();
      await waitText('#audio-analysis','Lydanalyse ferdig');
      return Number.parseFloat(await page.locator('[data-audio-metric="rms"]').textContent());
    };
    const initialRms=await analyzeAudio();
    assert.ok(Number.isFinite(initialRms));
    assert.equal(await page.locator('#audio-analysis [data-audio-band]').count(),6);
    assert.equal(await page.locator('#audio-analysis [data-audio-bar]').count(),1);
    assert.equal(await page.locator('#apply').isDisabled(),true);
    // RC18: compare two rendered versions without committing the proposal.
    await propose('Sett mastervolum til -6 dB');
    await page.locator('#compare-audio').click();
    await waitText('#audio-comparison','Før–etter målt');
    assert.equal(await page.locator('#audio-comparison audio').count(),2);
    assert.equal(await page.locator('#audio-comparison [data-compare-band]').count(),6);
    const measured=await page.locator('[data-compare-metric="rms"] strong').textContent();
    const levels=measured.match(/-?\d+(?:\.\d+)?/g).map(Number);
    assert.ok(Math.abs(levels[1]-levels[0]+6)<.2,'master proposal must reduce rendered RMS by 6 dB');
    assert.equal(await page.locator('#master-gain').inputValue(),'0');
    await apply();
    assert.equal(await page.locator('#master-gain').inputValue(),'-6');
    assert.equal(await page.locator('#audio-comparison audio').count(),0);
    const reducedRms=await analyzeAudio();
    assert.ok(Math.abs(reducedRms-initialRms+6)<.2);
    await page.locator('#undo').click();
    assert.equal(await page.locator('#master-gain').inputValue(),'0');
    await analyzeAudio();
    // RC20: choose a whole-mix direction, compare measured audio, then undo.
    assert.equal(await page.locator('#mix-styles [data-mix-style]').count(),5);
    await workspace('mix');
    const clubKick=page.locator('[data-channel="kick"] [data-mix="gain"]');
    const originalKick=Number(await clubKick.inputValue());
    await page.locator('[data-mix-style="club"] button').click();
    await waitText('#preview','Energisk klubbmiks');
    assert.equal(Number(await clubKick.inputValue()),originalKick);
    await page.locator('#compare-audio').click();
    await waitText('#audio-comparison','Før–etter målt');
    assert.equal(await page.locator('#audio-comparison audio').count(),2);
    await apply();
    assert.equal(Number(await clubKick.inputValue()),originalKick+2);
    await page.locator('#undo').click();
    assert.equal(Number(await clubKick.inputValue()),originalKick);
    // RC23: kick-triggered bass ducking is revision-bound and produces a different rendered waveform.
    await workspace('automation');
    await page.locator('#production-track').selectOption('bassen');
    await page.locator('#duck-depth').fill('18');
    await page.locator('#duck-release').fill('100');
    await page.locator('#duck-propose').click();
    await waitText('#preview','rytmisk demping');
    await apply();
    await waitText('#production-lanes','Sidechain: 18 dB');
    const duckPromise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#wav').click();
    const duckBytes=await fs.readFile(await (await duckPromise).path());
    assert.equal(duckBytes.length,wavBytes.length);
    assert.notDeepEqual(duckBytes,wavBytes,'ducking must change actual rendered audio');
    await page.locator('#undo').click();
    await waitText('#production-lanes','Ingen produksjonseffekter aktivert');
    // RC19: real isolated audio rendering, without changing the project.
    await page.locator('#review-mix').click();
    await waitText('#mix-review','Mikserevisjon ferdig');
    assert.equal(await page.locator('#mix-review [data-review-track]').count(),4);
    assert.equal(await page.locator('#apply').isDisabled(),true);
    assert.equal(await page.locator('#master-gain').inputValue(),'0');
    // RC11: 16-bar arrangement and actual automation on the exported waveform.
    await propose('Sett arrangementet til 16 takter');
    await apply();
    await waitText('#bars','16 takter');
    await waitText('#mix-review','Gjennomfør ny mikserevisjon');
    await workspace('automation');
    await page.locator('#auto-track').selectOption('basstrommen');
    await page.locator('#auto-bar').selectOption('16');
    await page.locator('#auto-value').fill('-12');
    await page.locator('#auto-add').click();
    await apply();
    await waitText('#automation','Takt 16: -12 dB');
    await page.locator('#undo').click();
    await waitText('#automation','Ingen automatiseringspunkter');
    await propose('Sett arrangementet til 1 takter');
    await apply();

    // Attenuate all audible instruments at the first bar. Compare PCM energy.
    for(const alias of ['basstrommen','skarptrommen','hi-haten','bassen']){
      await propose('Automatiser volum på '+alias+' i takt 1 til -60 dB');
      await apply();
    }
    const quietPromise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#wav').click();
    const quiet=await quietPromise;
    const quietBytes=await fs.readFile(await quiet.path());
    const energy=bytes=>{let sum=0;for(let i=44;i+1<bytes.length;i+=2){const x=bytes.readInt16LE(i);sum+=x*x;}return sum;};
    assert.ok(energy(quietBytes)<energy(wavBytes)*.01,'automation must attenuate the actual rendered waveform');
    await waitText('#audio-analysis','Mål lydsignalet på nytt');
    const quietRms=await analyzeAudio();
    assert.ok(Number.isFinite(quietRms)&&quietRms<initialRms-40,'actual audio analysis must reflect attenuation');

    // RC15 sound library and isolated audition.
    await workspace('synth');
    assert.equal(await page.locator('#sound-library [data-preset]').count(),24);
    const beforeBars=await page.locator('#bars').textContent();
    await page.getByRole('button',{name:'Lytt til dyp 808',exact:true}).click();
    await waitText('#status','Lydprøve: dyp 808');
    assert.equal(await page.locator('#bars').textContent(),beforeBars);
    assert.equal(await page.locator('#apply').isDisabled(),true);
    await page.locator('[data-library="kick"] [data-preset="dyp 808"]').click();
    await apply();
    assert.equal(await page.locator('[data-library="kick"] [data-preset="dyp 808"]').getAttribute('aria-pressed'),'true');
    await page.locator('[data-add-instrument="perkusjon"]').click();
    await apply();
    await workspace('arrangement');
    assert.ok(await page.locator('#tracks .track').count()===4);
    await workspace('mix');
    assert.ok(await page.locator('[data-channel="perc"]').count()===1);
    await page.locator('[data-channel="perc"] [data-mix="solo"]').click();
    const percPromise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#wav').click();
    const percBytes=await fs.readFile(await (await percPromise).path());
    assert.equal(percBytes.toString('ascii',0,4),'RIFF');
    assert.ok(energy(percBytes)>0,'percussion preset must create actual audio');
    // RC23 low-pass on an isolated percussion track attenuates its high-frequency noise.
    await workspace('automation');
    await page.locator('#production-track').selectOption('perkusjonen');
    await page.locator('#filter-bar').selectOption('1');
    await page.locator('#filter-hz').fill('80');
    await page.locator('#filter-propose').click();
    await apply();
    await waitText('#production-lanes','Takt 1 = 80 Hz');
    const filteredPromise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#wav').click();
    const filteredBytes=await fs.readFile(await (await filteredPromise).path());
    assert.ok(energy(filteredBytes)<energy(percBytes)*.2,'low-pass must attenuate rendered percussion audio');
    await page.locator('#undo').click();
    await workspace('mix');

    await page.locator('[data-channel="perc"] [data-mix="solo"]').click();
    // RC21: compose in an empty range and preserve previously committed notes.
    await workspace('piano');
    await page.locator('#compose-kind').selectOption('akkorder');
    await page.locator('#compose-key').selectOption('C');
    await page.locator('#compose-mode').selectOption('dur');
    await page.locator('#compose-from').selectOption('1');
    await page.locator('#compose-to').selectOption('1');
    await page.locator('#compose-progression').selectOption('filmisk');
    await page.locator('#compose-propose').click();
    await waitText('#preview','3 nye noter');
    await apply();
    const existingPianoTracks=await page.locator('#piano .piano-name').count();
    await page.locator('#compose-kind').selectOption('melodi');
    await page.locator('#compose-propose').click();
    await waitText('#preview','5 nye noter');
    assert.equal(await page.locator('#piano .piano-name').count(),existingPianoTracks);
    await apply();
    assert.equal(await page.locator('#piano .piano-name').count(),existingPianoTracks+1);
    await page.locator('#compose-propose').click();
    await waitText('#status','Området inneholder allerede noter');
    assert.equal(await page.locator('#apply').isDisabled(),true);
    await page.locator('#undo').click();
    assert.equal(await page.locator('#piano .piano-name').count(),existingPianoTracks);
    // RC22: shape actual rhythm density while keeping the original project until approval.
    await workspace('arrangement');
    assert.equal(await page.locator('#drama-propose').isDisabled(),true);
    await propose('Sett arrangementet til 8 takter');
    await apply();
    assert.equal(await page.locator('#drama-energy [data-energy-bar]').count(),8);
    const originalEnergy=await page.locator('#drama-energy').textContent();
    await page.locator('#drama-profile').selectOption('club');
    await page.locator('#drama-propose').click();
    await waitText('#preview','Klubboppbygging');
    assert.equal(await page.locator('#drama-energy').textContent(),originalEnergy);
    await apply();
    await waitText('#drama-energy','breakdown');
    assert.notEqual(await page.locator('#drama-energy').textContent(),originalEnergy);
    await page.locator('#undo').click();
    assert.equal(await page.locator('#drama-energy').textContent(),originalEnergy);
    // RC24: verify transition placement, audible render difference, and removal.
    await workspace('arrangement');
    await page.locator('#transition-kind').selectOption('riser');
    await page.locator('#transition-bar').selectOption('4');
    await page.locator('#transition-gain').fill('-12');
    await page.locator('#transition-add').click();
    await waitText('#preview','riser i takt 4');
    assert.equal(await page.locator('#transition-lane [data-transition]').count(),0);
    await page.locator('#compare-audio').click();
    await waitText('#audio-comparison','Før–etter målt');
    assert.equal(await page.locator('#audio-comparison audio').count(),2);
    assert.equal(await page.locator('#audio-comparison').getAttribute('data-pcm-changed'),'true','riser must affect real rendered PCM');
    await apply();
    assert.equal(await page.locator('#transition-lane [data-transition="riser:4"]').count(),1);
    await page.locator('#undo').click();
    assert.equal(await page.locator('#transition-lane [data-transition]').count(),0);
    // RC26: real 48 kHz stereo stem export, matching the full mix duration.
    await page.locator('#wav-rate').selectOption('48000');
    await page.locator('#wav-source').selectOption('mix');
    const mix48Promise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#wav').click();
    const mix48=await fs.readFile(await (await mix48Promise).path());
    assert.equal(mix48.readUInt32LE(24),48000);
    await page.locator('#wav-source').selectOption('track:kick');
    const kick48Promise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#wav').click();
    const kick48=await fs.readFile(await (await kick48Promise).path());
    assert.equal(kick48.length,mix48.length);
    assert.equal(kick48.readUInt32LE(24),48000);
    assert.ok(energy(kick48)>0);
    assert.notDeepEqual(kick48,mix48);
    await page.locator('#wav-source').selectOption('mix');
    await page.locator('#wav-rate').selectOption('44100');
    // RC29: a real ZIP export contains aligned WAVs and the editable project.
    await page.locator('#wav-rate').selectOption('48000');
    const bundlePromise=page.waitForEvent('download',{timeout:60000});
    await page.locator('#stem-zip').click();
    const bundle=await fs.readFile(await (await bundlePromise).path());
    assert.equal(bundle.readUInt32LE(0),0x04034b50);
    const packed=new Map();
    for(let pos=0;bundle.readUInt32LE(pos)===0x04034b50;){
      const size=bundle.readUInt32LE(pos+18),n=bundle.readUInt16LE(pos+26),extra=bundle.readUInt16LE(pos+28);
      const name=bundle.toString('utf8',pos+30,pos+30+n),start=pos+30+n+extra;
      packed.set(name,bundle.subarray(start,start+size));pos=start+size;
    }
    const manifest=JSON.parse(packed.get('manifest.json').toString());
    assert.equal(manifest.sampleRate,48000);
    assert.ok(manifest.files.length>=5);
    assert.equal(packed.get('mix.wav').length,mix48.length);
    for(const entry of manifest.files){
      const wav=packed.get(entry.name);
      assert.equal(wav.toString('ascii',0,4),'RIFF');
      assert.equal(wav.readUInt32LE(24),48000);
      assert.equal(wav.length,44+manifest.frames*4);
    }
    assert.equal(JSON.parse(packed.get('project.json').toString()).schema,'aha-music-project');
    await waitText('#stem-progress','Lydpakke klargjort');
    await page.locator('#wav-rate').selectOption('44100');
    // RC25: extend to 64 bars and edit/copy distant material without rendering all note cells.
    await workspace('arrangement');
    await page.locator('#arr-length').selectOption('64');
    await page.locator('#arr-resize').click();
    await apply();
    await waitText('#bars','64 takter');
    assert.equal(await page.locator('#edit-page option').count(),8);
    await page.locator('#edit-page').selectOption('7');
    assert.equal(await page.locator('#tracks .steps button[data-step="1023"]').count(),4);
    assert.equal(await page.locator('#tracks .steps button[data-step="0"]').count(),0);
    await page.locator('#copy-from').selectOption('1');
    await page.locator('#copy-to').selectOption('1');
    await page.locator('#copy-dest').selectOption('64');
    await page.locator('#copy-section').click();
    await waitText('#preview','Kopierer takt 1');
    await apply();
    assert.ok(await page.locator('#tracks .steps button[data-step="1023"]').count()>0);
    await page.locator('#undo').click();
    await page.locator('#edit-page').selectOption('0');
    // RC27: named project snapshot and actual recovery across a served reload.
    if(!process.env.AHA_PREVIEW_FILE){
      await workspace('projects');
      await page.locator('#version-name').fill('RC27 testversjon');
      await page.locator('#version-save').click();
      await waitText('#version-status','Versjon lagret');
      assert.equal(await page.locator('[data-version-name="RC27 testversjon"]').count(),1);
      const oldTempo=await page.locator('#tempo').textContent();
      await propose('Sett tempoet til 127 BPM');
      await apply();
      await waitText('#recovery-status','Automatisk lagret lokalt');
      await page.reload();
      await waitText('#tempo','127 BPM');
      await waitText('#recovery-status','Gjenopprettet lokalt');
      await workspace('projects');
      page.once('dialog',d=>d.accept());
      await page.locator('[data-version-name="RC27 testversjon"]').getByRole('button',{name:'Åpne'}).click();
      await waitText('#tempo',oldTempo);
      await page.locator('#history-undo').click();
      await waitText('#tempo','127 BPM');
    }
    // RC30: load three complete original productions, export actual audio, and undo the project switch.
    await workspace('projects');
    if(process.env.AHA_BROWSER==='webkit'){
      await workspace('arrangement');
      const cell=await page.locator('#tracks .steps button').first().boundingBox();
      assert.ok(cell.width>=44&&cell.height>=44,'touch editing targets must be at least 44 CSS pixels');
      await workspace('projects');
    }
    const priorBars=await page.locator('#bars').textContent();
    const {inspectBetaWav}=await import('./music-beta-audio-qa.mjs');
    const betaReport=[];
    for(const [id,bars,bpm] of [['house',32,118],['techno',32,144],['ambient',24,80]]){
      page.once('dialog',d=>d.accept());
      await page.locator('[data-beta-project="'+id+'"] button').click();
      await waitText('#bars',bars+' takter');
      await waitText('#tempo',bpm+' BPM');
      await page.locator('#wav-source').selectOption('mix');
      await page.locator('#wav-rate').selectOption('44100');
      const songPromise=page.waitForEvent('download',{timeout:90000});
      await page.locator('#wav').click();
      const song=await fs.readFile(await (await songPromise).path());
      assert.equal(song.toString('ascii',0,4),'RIFF');
      assert.equal(song.readUInt32LE(24),44100);
      assert.ok(Math.abs(song.length-(44+4*Math.ceil((bars*240/bpm+4)*44100)))<=4);
      const metrics=inspectBetaWav(song,{bars,bpm});
      betaReport.push({id,bars,bpm,...metrics});
      console.log('BETA_AUDIO '+JSON.stringify({id,peakDbfs:metrics.peakDbfs,rmsDbfs:metrics.rmsDbfs,saturatedSamples:metrics.saturatedSamples,durationSeconds:metrics.durationSeconds}));
      assert.ok(metrics.nonzeroFrames>0,id+' must render actual sound');
      assert.equal(metrics.saturatedSamples,0,id+' must not saturate PCM');
      assert.ok(metrics.barRmsDbfs.every(v=>v!==null),id+' must not have completely silent arrangement bars');
      await page.locator('#history-undo').click();
      await waitText('#bars',priorBars);
    }
    if(process.env.AHA_BETA_REPORT){await fs.mkdir(path.dirname(process.env.AHA_BETA_REPORT),{recursive:true});await fs.writeFile(process.env.AHA_BETA_REPORT,JSON.stringify({browser:process.env.AHA_BROWSER,offline:Boolean(process.env.AHA_PREVIEW_FILE),songs:betaReport},null,2));}
    await page.setViewportSize({width:390,height:844});
    await workspace('mix');
    assert.equal(await page.locator('#assistant-panel').isVisible(),false);
    await page.locator('#assistant-toggle').click();
    assert.equal(await page.locator('#assistant-panel').isVisible(),true);
    assert.equal(await page.locator('#play').isVisible(),true);
    assert.deepEqual(errors,[]);
    if(process.env.AHA_PREVIEW_FILE)assert.deepEqual(context.__ahaRemoteRequests,[],'standalone preview must not request remote HTTP resources');
    await context.close();
  } finally {
    if(browser)await browser.close();
    await new Promise(resolve=>server.close(resolve));
  }
});
