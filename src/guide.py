GUIDE = """How to read the evidence. Normally: error rate near 0, CPU and memory changes near 0,
own time small, about 10 metric samples. One or two failed requests are ordinary noise.
Check in this order:
1. crash: a service has clearly fewer than 10 metric samples.
2. memory: a service's memory rose a lot.
3. cpu: a service's CPU rose.
4. config: a service makes failed calls, but the service it called logged no 'request failed'.
   The cause is the CALLER.
5. errors: a service has many 'request failed' logs of its own.
6. latency: a service's OWN time is high. A caller with high latency but small own time is only
   waiting.
If none applies, answer no fault.
Keep the model guess unless the evidence clearly contradicts it."""