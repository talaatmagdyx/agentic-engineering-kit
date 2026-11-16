# Python profile reference task

A disposable example Python service should be used to verify AEK rather than testing against production code. It should contain one pure domain function, one mockable persistence port, one adapter and one API endpoint. The golden task deliberately includes a flawed implementation so reviewers and gate tests detect a regression, a type error and an unsafe SQL identifier. This documentation package does not claim that the example service or validation harness has been implemented.
