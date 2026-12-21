// Package main runs one exercise in a disposable browser worker.
// Only Go builtins are available. No host package bindings are registered.
package main

import (
	"encoding/json"
	"fmt"
	"go/parser"
	"go/token"
	"io"
	"reflect"
	"syscall/js"

	"github.com/traefik/yaegi/interp"
)

type test struct {
	Call string
	Want string
}

type result struct {
	Call string
	Want string
	Got  string
	Pass bool
}

func run(source string, tests []test) (out []result, err error) {
	defer func() {
		if reason := recover(); reason != nil {
			err = fmt.Errorf("Go execution stopped: %v", reason)
		}
	}()
	code := "package main\n" + source
	f, err := parser.ParseFile(token.NewFileSet(), "solution.go", code, parser.AllErrors)
	if err != nil {
		return nil, err
	}
	if len(f.Imports) != 0 {
		return nil, fmt.Errorf("Use Go builtins in the browser. Run external imports with the native lab kit.")
	}
	vm := interp.New(interp.Options{Stdout: io.Discard, Stderr: io.Discard})
	if _, err := vm.Eval(code); err != nil {
		return nil, err
	}
	for _, tc := range tests {
		want, err := vm.Eval(tc.Want)
		if err != nil {
			return nil, err
		}
		got, err := vm.Eval(tc.Call)
		if err != nil {
			return nil, fmt.Errorf("%s: %w", tc.Call, err)
		}
		if !got.IsValid() {
			return nil, fmt.Errorf("%s did not return a value", tc.Call)
		}
		out = append(out, result{tc.Call, tc.Want, fmt.Sprintf("%#v", got.Interface()), reflect.DeepEqual(got.Interface(), want.Interface())})
	}
	return out, nil
}

func main() {
	var tests []test
	if err := json.Unmarshal([]byte(js.Global().Get("goTests").String()), &tests); err != nil {
		panic(err)
	}
	results, err := run(js.Global().Get("goSource").String(), tests)
	if err != nil {
		js.Global().Set("goError", err.Error())
		return
	}
	b, err := json.Marshal(results)
	if err != nil {
		panic(err)
	}
	js.Global().Set("goResults", string(b))
}
