#!/usr/bin/env node
/**
 * Octra Vanity Address Generator
 * Generate Octra addresses with custom suffix
 * 
 * Usage:
 *   node octra-vanity.js <suffix>
 *   node octra-vanity.js abc --case-sensitive
 *   node octra-vanity.js xyz --workers 4
 */

const crypto = require('crypto');
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');
const os = require('os');

const BASE58_ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';

function base58Encode(buffer) {
    if (buffer.length === 0) return '';
    
    let num = BigInt('0x' + buffer.toString('hex'));
    let encoded = '';
    
    while (num > 0n) {
        const remainder = Number(num % 58n);
        num = num / 58n;
        encoded = BASE58_ALPHABET[remainder] + encoded;
    }
    
    // Add '1' for each leading zero byte
    for (const byte of buffer) {
        if (byte === 0) {
            encoded = '1' + encoded;
        } else {
            break;
        }
    }
    
    return encoded;
}

function createOctraAddress(publicKey) {
    const hash = crypto.createHash('sha256').update(publicKey).digest();
    return 'oct' + base58Encode(hash);
}

function generateKeypair() {
    // Generate Ed25519 keypair
    const { publicKey, privateKey } = crypto.generateKeyPairSync('ed25519');
    
    // Export raw keys
    const pubKeyRaw = publicKey.export({ type: 'spki', format: 'der' }).slice(-32);
    const privKeyRaw = privateKey.export({ type: 'pkcs8', format: 'der' }).slice(-32);
    
    return { publicKey: pubKeyRaw, privateKey: privKeyRaw };
}

function searchVanityAddress(suffix, caseSensitive = false, reportInterval = 10000) {
    const targetSuffix = caseSensitive ? suffix : suffix.toLowerCase();
    let attempts = 0;
    
    while (true) {
        attempts++;
        const { publicKey, privateKey } = generateKeypair();
        const address = createOctraAddress(publicKey);
        
        const addressSuffix = caseSensitive 
            ? address.slice(-suffix.length)
            : address.slice(-suffix.length).toLowerCase();
        
        if (addressSuffix === targetSuffix) {
            return {
                address,
                publicKey: publicKey.toString('hex'),
                privateKey: privateKey.toString('base64'),
                attempts
            };
        }
        
        // Report progress to main thread
        if (!isMainThread && attempts % reportInterval === 0) {
            parentPort.postMessage({ type: 'progress', attempts });
        }
    }
}

// Worker thread logic
if (!isMainThread) {
    const { suffix, caseSensitive, workerId } = workerData;
    const result = searchVanityAddress(suffix, caseSensitive);
    parentPort.postMessage({ type: 'found', ...result, workerId });
    process.exit(0);
}

// Main thread
async function main() {
    const args = process.argv.slice(2);
    
    if (args.length === 0 || args.includes('--help') || args.includes('-h')) {
        console.log(`
Octra Vanity Address Generator
==============================

Usage:
  node octra-vanity.js <suffix> [options]

Options:
  --case-sensitive    Match suffix with exact case (default: case-insensitive)
  --workers <n>       Number of worker threads (default: CPU cores)
  --help, -h          Show this help

Examples:
  node octra-vanity.js abc           # Find address ending with 'abc' (case-insensitive)
  node octra-vanity.js XYZ --case-sensitive
  node octra-vanity.js test --workers 8

Estimated Time (single thread ~50k keys/sec):
  1 char:  < 1 second
  2 char:  < 1 second  
  3 char:  1-5 seconds
  4 char:  30 sec - 2 min
  5 char:  15-60 minutes
  6 char:  15-40 hours
  7+ char: days to weeks (not recommended)

Note: Case-sensitive search takes ~2x longer due to smaller character pool.
`);
        process.exit(0);
    }

    const suffix = args[0];
    const caseSensitive = args.includes('--case-sensitive');
    
    // Validate suffix contains only Base58 characters
    const validChars = caseSensitive ? BASE58_ALPHABET : BASE58_ALPHABET.toLowerCase() + BASE58_ALPHABET.toUpperCase();
    for (const char of suffix) {
        if (!validChars.includes(char)) {
            console.error(`Error: Invalid character '${char}' in suffix.`);
            console.error(`Base58 alphabet: ${BASE58_ALPHABET}`);
            console.error(`Note: 0, O, I, l are not valid Base58 characters.`);
            process.exit(1);
        }
    }

    // Get worker count
    let numWorkers = os.cpus().length;
    const workersIdx = args.indexOf('--workers');
    if (workersIdx !== -1 && args[workersIdx + 1]) {
        numWorkers = parseInt(args[workersIdx + 1], 10) || numWorkers;
    }

    console.log(`\nSearching for address ending with: ${suffix}`);
    console.log(`Case sensitive: ${caseSensitive}`);
    console.log(`Workers: ${numWorkers}`);
    console.log(`\nSearching...\n`);

    const startTime = Date.now();

    if (numWorkers === 1) {
        // Single-threaded mode
        const result = searchVanityAddress(suffix, caseSensitive);
        const elapsed = ((Date.now() - startTime) / 1000).toFixed(2);
        
        console.log(`\n\n${'='.repeat(60)}`);
        console.log('VANITY ADDRESS FOUND!');
        console.log('='.repeat(60));
        console.log(`\nAddress:     ${result.address}`);
        console.log(`Public Key:  ${result.publicKey}`);
        console.log(`Private Key: ${result.privateKey}`);
        console.log(`\nAttempts:    ${result.attempts.toLocaleString()}`);
        console.log(`Time:        ${elapsed} seconds`);
        console.log(`Speed:       ${Math.round(result.attempts / (elapsed || 1)).toLocaleString()} keys/sec`);
        console.log('='.repeat(60));
        console.log('⚠️  SAVE YOUR PRIVATE KEY SECURELY!');
        console.log('='.repeat(60));
    } else {
        // Multi-threaded mode
        const workers = [];
        const workerAttempts = new Array(numWorkers).fill(0);
        let totalAttempts = 0;
        let lastLogTime = Date.now();
        
        const workerPromise = new Promise((resolve) => {
            for (let i = 0; i < numWorkers; i++) {
                const worker = new Worker(__filename, {
                    workerData: { suffix, caseSensitive, workerId: i }
                });
                
                worker.on('message', (msg) => {
                    if (msg.type === 'progress') {
                        workerAttempts[i] = msg.attempts;
                        totalAttempts = workerAttempts.reduce((a, b) => a + b, 0);
                        
                        const now = Date.now();
                        if (now - lastLogTime >= 500) { // Update setiap 500ms
                            const elapsed = (now - startTime) / 1000;
                            const speed = Math.round(totalAttempts / elapsed);
                            process.stdout.write(`\r🔍 Attempts: ${totalAttempts.toLocaleString()} | Speed: ${speed.toLocaleString()}/sec | Time: ${elapsed.toFixed(1)}s   `);
                            lastLogTime = now;
                        }
                    } else if (msg.type === 'found') {
                        // Terminate all workers when one finds the result
                        workers.forEach(w => w.terminate());
                        resolve(msg);
                    }
                });
                
                workers.push(worker);
            }
        });

        const result = await workerPromise;
        totalAttempts = workerAttempts.reduce((a, b) => a + b, 0) + result.attempts;
        const elapsed = ((Date.now() - startTime) / 1000).toFixed(2);

        console.log(`\n\n${'='.repeat(60)}`);
        console.log('VANITY ADDRESS FOUND!');
        console.log('='.repeat(60));
        console.log(`\nAddress:     ${result.address}`);
        console.log(`Public Key:  ${result.publicKey}`);
        console.log(`Private Key: ${result.privateKey}`);
        console.log(`\nFound by:    Worker ${result.workerId}`);
        console.log(`Total:       ~${totalAttempts.toLocaleString()} attempts`);
        console.log(`Time:        ${elapsed} seconds`);
        console.log(`Speed:       ${Math.round(totalAttempts / elapsed).toLocaleString()} keys/sec`);
        console.log('='.repeat(60));
        console.log('⚠️  SAVE YOUR PRIVATE KEY SECURELY!');
        console.log('='.repeat(60));
    }
}

main().catch(console.error);
