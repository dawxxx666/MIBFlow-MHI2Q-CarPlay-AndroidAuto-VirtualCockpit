MIBFlow 2.0.x shipped tests (run on a computer with python3; never on the MMI)

- python3 tests/mibflow/run_all_tests.py  - runs everything below.
- test_mibflow_200.py - package contract: files, checksums, GEM entries, uninstaller tuples,
  script syntax, ordering checks. Lines starting with "PRESENCE:" only prove that code/text
  is present; the behaviour of that code is tested elsewhere (see below).
- test_vc_status_behaviour.py - the real VC diagnostics script on controlled data (dash and
  bash), two samples like on the car; needs dash or bash.
- Behaviour of the Java layer (guidance-OFF probe, fast-OFF option, Quick Menu, contexts):
  SOURCE package, host_tests/T200.java (needs the stock Audi jar from the LuKa repository).
- Installer/uninstaller sandbox: SOURCE package, tests/test_install_sandbox_200.py.
No test runs the real QNX shell, the compositor or the cluster - that is the car test.
