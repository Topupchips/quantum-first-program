#!/usr/bin/env python3
"""Your first quantum program: entangle two qubits and measure them.

    python bell.py                 ideal simulator on your computer (default)
    python bell.py --noisy         simulated copy of a real IBM chip, with its noise
    python bell.py --hardware      a real IBM quantum computer (needs a free account)
    python bell.py --save-account  save your IBM key once so --hardware just works

The API key is never typed into this file. It is read from the
IBM_QUANTUM_TOKEN environment variable or from the account you saved.
"""

import argparse
import os
import sys

from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager


def build_bell_circuit() -> QuantumCircuit:
    """H on qubit 0, CNOT from 0 to 1, then measure both."""
    qc = QuantumCircuit(2)
    qc.h(0)        # qubit 0 becomes half 0, half 1
    qc.cx(0, 1)    # qubit 1 flips only when qubit 0 is 1, so now they are linked
    qc.measure_all()
    return qc


def run_simulator(qc: QuantumCircuit, shots: int) -> dict:
    """Perfect simulator that ships with Qiskit. No noise, no account."""
    from qiskit.primitives import StatevectorSampler

    job = StatevectorSampler().run([qc], shots=shots)
    return job.result()[0].data.meas.get_counts()


def run_on_backend(qc: QuantumCircuit, backend, shots: int) -> dict:
    """The part that is the same for a real chip and a fake one.

    1. Rewrite the circuit into the gates and wiring this chip really has.
    2. Send it with the Sampler primitive.
    3. Read back how many times each answer came out.
    """
    from qiskit_ibm_runtime import SamplerV2 as Sampler

    # Level 2 also picks the least noisy pair of qubits on the chip. That matters:
    # on the simulated chip, level 1 landed on a bad qubit and the match rate
    # dropped from about 99% to about 83%.
    pm = generate_preset_pass_manager(backend=backend, optimization_level=2)
    isa_circuit = pm.run(qc)

    sampler = Sampler(mode=backend)
    job = sampler.run([isa_circuit], shots=shots)
    job_id = job.job_id()
    print(f"Job sent: {job_id}")
    print("Waiting for the result. On real hardware you sit in a queue,")
    print("which can take seconds or hours. Ctrl+C is safe, the job keeps going.")
    result = job.result()
    try:
        seconds = job.usage()
        print(f"Quantum time used: {seconds} seconds")
    except Exception:
        pass  # fake backends do not report usage
    return result[0].data.meas.get_counts()


def connect():
    """Log in to IBM Quantum. Key from the environment, else the saved account."""
    from qiskit_ibm_runtime import QiskitRuntimeService

    token = os.environ.get("IBM_QUANTUM_TOKEN")
    if token:
        return QiskitRuntimeService(
            channel="ibm_quantum_platform",
            token=token,
            instance=os.environ.get("IBM_QUANTUM_INSTANCE"),  # your CRN, optional
        )
    return QiskitRuntimeService()  # uses what --save-account stored


def run_hardware(qc: QuantumCircuit, shots: int) -> dict:
    try:
        service = connect()
    except Exception as exc:
        sys.exit(f"Could not log in to IBM Quantum: {type(exc).__name__}: {exc}\n"
                 "Set IBM_QUANTUM_TOKEN (and IBM_QUANTUM_INSTANCE) or run "
                 "python bell.py --save-account. See the README.")
    backend = service.least_busy(simulator=False, operational=True)
    print(f"Real quantum computer: {backend.name} ({backend.num_qubits} qubits)")
    return run_on_backend(qc, backend, shots)


def run_noisy(qc: QuantumCircuit, shots: int) -> dict:
    """A simulation that copies the measured error rates of a real IBM chip.
    Still a simulator. Useful to see what noise looks like without an account."""
    from qiskit_ibm_runtime.fake_provider import FakeKingston

    backend = FakeKingston()
    print(f"Simulated copy of {backend.name} (not a real quantum computer)")
    return run_on_backend(qc, backend, shots)


def save_account() -> None:
    from qiskit_ibm_runtime import QiskitRuntimeService

    token = os.environ.get("IBM_QUANTUM_TOKEN")
    if not token:
        sys.exit("Set IBM_QUANTUM_TOKEN first. See the README.")
    QiskitRuntimeService.save_account(
        token=token,
        instance=os.environ.get("IBM_QUANTUM_INSTANCE"),
        set_as_default=True,
        overwrite=True,
    )
    print("Saved to ~/.qiskit/qiskit-ibm.json on this computer.")
    print("That file holds your key in plain text, so only do this on your own machine.")


def histogram(counts: dict, width: int = 40) -> str:
    """Tiny text bar chart, always showing all four possible answers."""
    total = sum(counts.values()) or 1
    lines = []
    for bits in ("00", "01", "10", "11"):
        n = counts.get(bits, 0)
        bar = "#" * round(width * n / total)
        lines.append(f"  {bits} | {bar:<{width}} {n:>5}  {100 * n / total:5.1f}%")
    return "\n".join(lines)


def match_rate(counts: dict) -> float:
    total = sum(counts.values()) or 1
    return (counts.get("00", 0) + counts.get("11", 0)) / total


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Entangle two qubits (a Bell state).")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--hardware", action="store_true", help="run on a real IBM quantum computer")
    mode.add_argument("--noisy", action="store_true", help="simulate a real chip's noise locally")
    mode.add_argument("--save-account", action="store_true", help="save your IBM key from the env")
    ap.add_argument("--shots", type=int, default=1024, help="how many times to run it")
    args = ap.parse_args(argv)

    if args.save_account:
        save_account()
        return 0

    qc = build_bell_circuit()
    print(qc.draw(output="text"))
    print()

    if args.hardware:
        counts = run_hardware(qc, args.shots)
    elif args.noisy:
        counts = run_noisy(qc, args.shots)
    else:
        print("Ideal simulator on this computer (add --hardware for the real thing)")
        counts = run_simulator(qc, args.shots)

    print(f"\nCounts after {args.shots} shots: {dict(sorted(counts.items()))}\n")
    print(histogram(counts))
    print(f"\nThe two qubits matched {100 * match_rate(counts):.1f}% of the time.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
