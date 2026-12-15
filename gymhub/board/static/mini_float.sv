// Course 2 • A two-stage, globally stalled floating-point multiplier.
// Teaching format only. E=0 and E=15 read as zero. Tiny results flush before
// rounding. Large results saturate. Round other results to nearest, ties to even.
// Run with Verilator 5
//   $ verilator --binary --top-module tb mini_float.sv
//   $ ./obj_dir/Vtb
`timescale 1ns/1ps
module mini_float (
    input  logic clk, reset, in_valid, out_ready,
    input  logic [7:0] a, b,
    output logic in_ready, out_valid,
    output logic [7:0] result
);
    logic raw_valid, negative, zero;
    logic [7:0] product;
    logic signed [5:0] exponent;

    // Stage 2 logic. The raw product has six fractional bits.
    function automatic logic [7:0] pack_product(
        input logic sign_bit, is_zero,
        input logic signed [5:0] exp_in,
        input logic [7:0] p
    );
        logic [3:0] kept;
        logic guard_bit, sticky;
        logic [4:0] rounded;
        logic signed [5:0] e;
        e = exp_in;
        if (p[7]) begin
            e = e + 1;
            kept = p[7:4];
            guard_bit = p[3];
            sticky = |p[2:0];
        end else begin
            kept = p[6:3];
            guard_bit = p[2];
            sticky = |p[1:0];
        end
        rounded = {1'b0, kept} + {4'b0, guard_bit && (sticky || kept[0])};
        if (is_zero || e < 1)
            return 8'h00;
        if (rounded[4]) begin
            rounded = 5'd8;
            e = e + 1;
        end
        if (e > 14)
            return {sign_bit, 7'h77};
        return {sign_bit, e[3:0], rounded[2:0]};
    endfunction

    assign in_ready = !reset && (!out_valid || out_ready);
    always_ff @(posedge clk) begin
        if (reset) begin
            raw_valid <= 0;
            out_valid <= 0;
        end else if (in_ready) begin
            raw_valid <= in_valid;
            negative <= a[7] ^ b[7];
            zero <= a[6:3] == 0 || b[6:3] == 0 || a[6:3] == 15 || b[6:3] == 15;
            exponent <= $signed({2'b0,a[6:3]}) + $signed({2'b0,b[6:3]}) - 6'sd7;
            product <= {1'b1,a[2:0]} * {1'b1,b[2:0]};
            out_valid <= raw_valid;
            result <= pack_product(negative, zero, exponent, product);
        end
    end
endmodule

// Testbench only. Compare against a nearest-value search using exact integers.
module tb;
    logic clk = 0, reset, in_valid, out_ready, in_ready, out_valid;
    logic [7:0] a, b, result;
    mini_float dut (.*);

    // Magnitude in units of 1/512. No rounding occurs here.
    function automatic longint unsigned units(input logic [6:0] bits);
        if (bits[6:3] == 0 || bits[6:3] == 15) return 0;
        return (64'd8 + 64'(bits[2:0])) << (bits[6:3] - 1);
    endfunction

    function automatic logic [7:0] nearest(input logic [7:0] x, y);
        longint unsigned target, candidate, best_distance, distance;
        logic [6:0] best;
        target = units(x[6:0]) * units(y[6:0]);
        if (target < 4096) return 0; // 2^-6 in units of 2^-18
        best_distance = '1;
        best = 0;
        for (int k = 8; k <= 119; k++) begin
            candidate = units(k[6:0]) * 512;
            distance = target > candidate ? target - candidate : candidate - target;
            if (distance < best_distance || (distance == best_distance && !k[0])) begin
                best_distance = distance;
                best = k[6:0];
            end
        end
        return {x[7] ^ y[7], best};
    endfunction

    task automatic tick;
        #5 clk = 1;
        #5 clk = 0;
    endtask

    logic [7:0] expected[$];
    int sent = 0, received = 0, cycle = 0;
    initial begin
        reset = 1;
        in_valid = 0;
        out_ready = 1;
        tick();
        reset = 0;
        // Fill both slots, then clear while blocked. No old result may escape.
        in_valid = 1;
        a = 8'h3c;
        b = 8'h3c;
        tick();
        tick();
        out_ready = 0;
        reset = 1;
        tick();
        if (out_valid) $fatal(1, "reset left output valid");
        reset = 0;
        in_valid = 0;
        tick();
        if (out_valid) $fatal(1, "reset left first stage valid");

        while (received < 65536) begin
            if (cycle > 120000) $fatal(1, "pipeline failed to drain");
            out_ready = (cycle % 7 != 3 && cycle % 7 != 4);
            if (!in_valid && sent < 65536 && cycle % 11 != 5) begin
                {a,b} = sent[15:0];
                in_valid = 1;
            end
            #1;
            if (out_valid) begin
                if (expected.size() == 0 || result !== expected[0])
                    $fatal(1, "pair %04x returned %02x", received, result);
                if (out_ready) begin
                    void'(expected.pop_front());
                    received++;
                end
            end
            if (in_valid && in_ready) begin
                expected.push_back(nearest(a,b));
                sent++;
            end
            begin
                logic accepted, stalled;
                logic [7:0] held;
                accepted = in_valid && in_ready;
                stalled = out_valid && !out_ready;
                held = result;
                tick();
                if (stalled && (!out_valid || result !== held))
                    $fatal(1, "output changed during stall");
                if (accepted) in_valid = 0;
            end
            cycle++;
        end
        if (out_valid || expected.size() != 0 || sent != received) $fatal(1, "extra result");
        $display("PASS - 65536 input pairs, stalls, bubbles and reset");
        $finish;
    end
endmodule
