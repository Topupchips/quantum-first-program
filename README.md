# Quantum First Program

Run your first program on a real quantum computer. For free.

It is about 10 lines of actual quantum code. It links two qubits together (this is called entanglement), measures them, and shows you that they come out matching. You can run it on a simulator on your laptop in 5 seconds, then send the exact same circuit to one of IBM's real machines.

## Run it in 3 steps

1. Install it.

   ```
   git clone <this repo>
   cd quantum-first-program
   pip install -r requirements.txt
   ```

2. Run it on the simulator. No account needed.

   ```
   python bell.py
   ```

3. Run it on a real quantum computer. This needs a free IBM account, see the next section.

   ```
   python bell.py --hardware
   ```

## What you will see

This is real output from `python bell.py`:

```
        ┌───┐      ░ ┌─┐   
   q_0: ┤ H ├──■───░─┤M├───
        └───┘┌─┴─┐ ░ └╥┘┌─┐
   q_1: ─────┤ X ├─░──╫─┤M├
             └───┘ ░  ║ └╥┘
meas: 2/══════════════╩══╩═
                      0  1 

Ideal simulator on this computer (add --hardware for the real thing)

Counts after 1024 shots: {'00': 479, '11': 545}

  00 | ###################                        479   46.8%
  01 |                                              0    0.0%
  10 |                                              0    0.0%
  11 | #####################                      545   53.2%

The two qubits matched 100.0% of the time.
```

Each "shot" is one run. Every time, the answer is `00` or `11`. Never `01` or `10`. Which one you get is random, but the two qubits always agree. Your split between `00` and `11` will be a little different each run.

## Getting on the real hardware (free)

IBM's free tier is called the Open Plan. As of December 2026 it gives you up to 10 minutes of quantum computer time per rolling 28 days ([plans overview](https://quantum.cloud.ibm.com/docs/en/guides/plans-overview)). That sounds tiny, but this program only uses a small slice of it per run, and the script prints how much you used. IBM also has an opt-in offer for active Open Plan users of 180 extra minutes over 12 months ([details](https://www.ibm.com/quantum/blog/open-plan-updates)).

Setup, following [IBM's guide](https://quantum.cloud.ibm.com/docs/en/guides/cloud-setup):

1. Go to [quantum.cloud.ibm.com](https://quantum.cloud.ibm.com) and sign in with an IBMid or a Google account. Create an IBM Cloud account if it asks you to.
2. Open the [Instances page](https://quantum.cloud.ibm.com/instances) and create an instance on the **Open Plan**. Open Plan instances live in the `us-east` region.
3. On the dashboard, create an **API key** and copy it somewhere safe. On the Instances page, hover over your instance's **CRN** and copy that too ([where to find both](https://quantum.cloud.ibm.com/docs/en/guides/save-credentials)).
4. Put them in environment variables. Do not paste them into the code.

   Mac or Linux:
   ```
   export IBM_QUANTUM_TOKEN="your-api-key"
   export IBM_QUANTUM_INSTANCE="your-instance-crn"
   ```
   Windows PowerShell:
   ```
   $env:IBM_QUANTUM_TOKEN="your-api-key"
   $env:IBM_QUANTUM_INSTANCE="your-instance-crn"
   ```
5. Run it.

   ```
   python bell.py --hardware
   ```

If you do not want to set the variables every time, run `python bell.py --save-account` once. That calls Qiskit's `save_account` and stores the key in `~/.qiskit/qiskit-ibm.json` on your computer, outside this folder. The file is plain text, so only do it on a machine that is yours.

The script picks the least busy real machine, sends the job, and waits. You are in a queue with everyone else, so it can take a few seconds or a few hours.

IBM moves buttons around on this site fairly often. If a step does not match what you see, the linked docs are the source of truth.

## Real hardware is noisy

On a real machine the two bits match **most** of the time, not always. Expect a few percent of `01` and `10`. That is not a bug in your code. Real qubits are fragile and sometimes flip or get read wrong.

You can preview this without an account. `python bell.py --noisy` runs a simulation that copies the measured error rates of a real IBM chip. This is real output from it:

```
Simulated copy of fake_kingston (not a real quantum computer)

Counts after 1024 shots: {'00': 519, '01': 4, '10': 5, '11': 496}

  00 | ####################                       519   50.7%
  01 |                                              4    0.4%
  10 |                                              5    0.5%
  11 | ###################                        496   48.4%

The two qubits matched 99.1% of the time.
```

To be clear about what is in this README: the two printouts above are from simulators. There is no real hardware printout here. Yours from `--hardware` will look like the noisy one, with different numbers, and the mismatch rate depends on which machine and which qubits you land on that day.

## How it works

Three lines do everything:

```python
qc.h(0)        # put qubit 0 into a 50/50 mix of 0 and 1
qc.cx(0, 1)    # flip qubit 1 only if qubit 0 is 1
qc.measure_all()
```

After the first two lines the pair is in a "Bell state". Neither qubit has a set value yet, but they are tied together: whatever one turns out to be when you measure it, the other will be the same.

For real hardware there are two extra steps, both taken from IBM's docs:

- **Transpile.** Real chips do not have an H gate or a CNOT gate. They have their own small set of gates, and only some qubits are wired to each other. `generate_preset_pass_manager` rewrites the circuit to fit the chip and picks a good pair of qubits.
- **Sample.** `SamplerV2` sends the circuit, runs it 1024 times, and returns how many times each answer came out.

Docs this follows: [hello world](https://quantum.cloud.ibm.com/docs/en/guides/hello-world), [initialize your account](https://quantum.cloud.ibm.com/docs/en/guides/initialize-account), [save credentials](https://quantum.cloud.ibm.com/docs/en/guides/save-credentials).

## "Spooky action at a distance"

That was Einstein's name for this, and he meant it as a complaint. The matching is real and it has been tested many times. But two honest points:

- **It does not send messages faster than light.** You cannot choose whether your qubit comes out 0 or 1. It is random. So you cannot use it to signal anything. You only notice the match later, when you compare both results the normal way.
- **This program does not prove the spooky part.** Two coins glued together would also always match. What makes entanglement different shows up when you measure the qubits in other directions (a Bell test). This repo is the first step, not the proof.

Also, the two qubits here sit a fraction of a millimetre apart on the same chip. Nothing is at a distance.

## Tests

```
pip install pytest
pytest
```

They run offline in about 20 seconds and never contact IBM.

## Limits

- Tested with qiskit 2.6.3, qiskit-ibm-runtime 0.52.1 and qiskit-aer 0.18.4 on Python 3.13. IBM changes this library often. If something breaks, check the linked docs.
- The free minutes, the sign-up steps and the machines on the Open Plan are IBM's call and can change.
- Queue times are out of your hands.
- `--noisy` is a simulation built from a snapshot of one chip. It is a preview, not a measurement.
- Your API key is a password. Keep it in the environment variable or the saved account. Never commit it.

## License

MIT. See [LICENSE](LICENSE).
