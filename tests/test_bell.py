"""Offline tests. Nothing here talks to IBM."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bell


def test_circuit_is_h_then_cnot_then_measure():
    qc = bell.build_bell_circuit()
    ops = [(inst.operation.name, [qc.find_bit(q).index for q in inst.qubits]) for inst in qc.data]
    assert ops[0] == ("h", [0]) and ops[1] == ("cx", [0, 1])
    assert qc.count_ops()["measure"] == 2


def test_ideal_simulator_only_gives_matching_bits():
    counts = bell.run_simulator(bell.build_bell_circuit(), 2000)
    assert set(counts) == {"00", "11"} and sum(counts.values()) == 2000
    assert 800 < counts["00"] < 1200  # roughly half and half
    assert bell.match_rate(counts) == 1.0


def test_backend_path_on_a_fake_chip():
    """Same transpile + SamplerV2 code as real hardware, on a local fake backend."""
    counts = bell.run_noisy(bell.build_bell_circuit(), 2000)
    assert sum(counts.values()) == 2000
    rate = bell.match_rate(counts)
    assert 0.9 < rate  # mostly matching, noise allowed


def test_histogram_and_match_rate():
    text = bell.histogram({"00": 30, "11": 60, "01": 10})
    assert [line.split("|")[0].strip() for line in text.splitlines()] == ["00", "01", "10", "11"]
    assert "30.0%" in text and "0.0%" in text
    assert bell.match_rate({"00": 30, "11": 60, "01": 10}) == 0.9


def test_hardware_uses_env_token_and_never_prints_it(monkeypatch, capsys):
    import qiskit_ibm_runtime
    from qiskit_ibm_runtime.fake_provider import FakeKingston

    seen = {}

    class FakeService:
        def __init__(self, **kwargs):
            seen.update(kwargs)

        def least_busy(self, **kwargs):
            seen["least_busy"] = kwargs
            return FakeKingston()

    monkeypatch.setattr(qiskit_ibm_runtime, "QiskitRuntimeService", FakeService)
    monkeypatch.setenv("IBM_QUANTUM_TOKEN", "not-a-real-key-123")
    monkeypatch.setenv("IBM_QUANTUM_INSTANCE", "crn:fake")
    assert bell.main(["--hardware", "--shots", "200"]) == 0
    assert seen["token"] == "not-a-real-key-123" and seen["instance"] == "crn:fake"
    assert seen["channel"] == "ibm_quantum_platform"
    assert seen["least_busy"] == {"simulator": False, "operational": True}
    assert "not-a-real-key-123" not in capsys.readouterr().out
