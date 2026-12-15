// Elastic pipeline lab. Payloads are transaction IDs so reordering is visible.
// Keep both testbench modules unchanged. Replace only elastic_pipe to try your design.
// $ verilator --binary --top-module elastic_tb elastic_lab.sv
// $ ./obj_dir/Velastic_tb
`timescale 1ns/1ps
module elastic_pipe #(parameter int DEPTH=2, WIDTH=8) (
    input logic clk, reset, in_valid, out_ready,
    input logic [WIDTH-1:0] in_data,
    output logic in_ready, out_valid,
    output logic [WIDTH-1:0] out_data
);
    logic [DEPTH-1:0] valid;
    logic [WIDTH-1:0] data [DEPTH];
    logic ready [DEPTH+1];

    // A vacant slot can accept a word even when the next slot cannot move.
    always_comb begin
        ready[DEPTH] = out_ready;
        for (int i=DEPTH-1; i>=0; i--)
            ready[i] = !valid[i] || ready[i+1];
    end
    assign in_ready = !reset && ready[0];
    assign out_valid = valid[DEPTH-1];
    assign out_data = data[DEPTH-1];

    always_ff @(posedge clk) begin
        if (reset) valid <= '0;
        else begin
            if (ready[0]) begin
                valid[0] <= in_valid;
                data[0] <= in_data;
            end
            for (int i=1; i<DEPTH; i++) begin
                if (ready[i]) begin
                    valid[i] <= valid[i-1];
                    data[i] <= data[i-1];
                end
            end
        end
    end
endmodule

// Independent checker. Each token has an earliest possible delivery edge.
// A queue tracks order. A count predicts whether there is any free slot.
module exercise_depth #(parameter int DEPTH=2) (output logic done);
    logic clk=0, reset, in_valid, out_ready, in_ready, out_valid;
    logic [7:0] in_data, out_data;
    elastic_pipe #(.DEPTH(DEPTH)) dut (.*);
    logic [7:0] queue[$];
    int due[$];
    int cycle, pattern;
    task automatic step(input bit clear, offer, take);
        bit expected_valid, expected_ready;
        reset = clear;
        out_ready = take;
        if (reset) in_valid = 0;
        else if (offer) in_valid = 1; // Unaccepted offers persist.
        #1;
        expected_valid = 0;
        if (due.size()>0) expected_valid = due[0]<=cycle;
        expected_ready = !clear && (queue.size()<DEPTH || take);
        if (in_ready !== expected_ready)
            $fatal(1,"depth %0d pattern %h edge %0d wrong input ready",DEPTH,pattern,cycle);
        if (clear) begin
            queue.delete();
            due.delete();
        end else begin
            if (out_valid !== expected_valid)
                $fatal(1,"depth %0d pattern %h edge %0d wrong output valid",DEPTH,pattern,cycle);
            if (expected_valid) begin
                if (out_data !== queue[0])
                    $fatal(1,"depth %0d pattern %h edge %0d expected %h got %h",DEPTH,pattern,cycle,queue[0],out_data);
                if (take) begin
                    void'(queue.pop_front());
                    void'(due.pop_front());
                end
            end
            if (in_valid && in_ready) begin
                queue.push_back(in_data);
                due.push_back(cycle+DEPTH);
            end
        end
        #4 clk = 1;
        #5 clk = 0;
        if (reset) begin
            if (out_valid) $fatal(1,"reset left a valid output");
            in_data = 8'h30;
        end else if (in_valid && expected_ready) begin
            in_valid = 0;
            in_data++;
        end
        cycle++;
    endtask

    initial begin
        done=0;
        cycle=0;
        step(1,0,0);
        repeat(DEPTH) step(0,1,0);
        step(1,0,0); // Flush a full pipeline.
        for (pattern=0;pattern<4096;pattern++) begin
            cycle=0;
            step(1,0,0);
            for (int i=0;i<6;i++) step(0,pattern[2*i],pattern[2*i+1]);
            repeat(DEPTH+2) step(0,0,1);
            if (queue.size()!=0 || out_valid) $fatal(1,"failed to drain");
        end
        done=1;
    end
endmodule

module elastic_tb;
    wire d1,d2,d5;
    exercise_depth #(.DEPTH(1)) one(d1);
    exercise_depth #(.DEPTH(2)) two(d2);
    exercise_depth #(.DEPTH(5)) five(d5);
    initial begin
        wait(d1 && d2 && d5);
        $display("PASS - 4096 schedules at each depth 1, 2, 5");
        $finish;
    end
endmodule
