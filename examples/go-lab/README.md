# Go ferry labs

The course lives in `gymhub/curricula/golang.gym.md`. Each Go lab is a checklist with a matching slug in `gymhub/board/static/go-lab/labs.json`. Its editor runs examples locally in a disposable Web Worker. Only the checklist response goes to the board. Completion is self-reported, including for learners who use the downloadable module.

After editing examples, regenerate the download and test both runtimes from the repository root.

```sh
python3 examples/go-lab/package.py
node examples/go-lab/test-wasm.cjs
python3 -m pytest tests/test_go_course.py
```

The download targets Go 1.22 or later. The browser uses Yaegi with no imported packages. Use the native tests to check compiler behavior. The five-second worker timeout stops blocked runs.

To rebuild the browser runtime itself, run `sh examples/go-lab/build.sh` with Go 1.27.5. Commit the compressed binary, its matching JS adapter and the license notices together. Building requires access to the Go module cache or proxy. Running exercises needs only the board’s static assets.
