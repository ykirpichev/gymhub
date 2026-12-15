// Simulation only. The checker sees both the retirement bus and real store port.
module tb;
    logic clk=0, reset=1;
    logic [31:0] pc, insn, addr, store_data, load_data, retire_pc, retire_insn, write_data;
    logic [4:0] write_rd;
    logic mem_read, mem_write, retire, reg_write, stall, redirect;
    logic [31:0] rom [1024], ram [256];
    cpu core (.*);
    assign insn = rom[pc[11:2]];
    assign load_data = ram[addr[9:2]];

    always @(posedge clk) begin
        if (!reset && (pc[1:0] != 0 || pc >= 4096)) $fatal(1,"fetch %h",pc);
        if (mem_read || mem_write) begin
            if (addr[1:0] != 0 || addr >= 1024) $fatal(1,"data address %h",addr);
        end
        if (mem_read) $display("LOAD %08x",addr);
        if (mem_write) begin
            $display("STORE %08x %08x",addr,store_data);
            ram[addr[9:2]] <= store_data;
        end
    end

    initial begin
        $readmemh("program.hex",rom);
        $readmemh("data.hex",ram);
        #5 clk=1;
        #5 clk=0;
        reset=0;
        for (int cycle=1;cycle<=5000;cycle++) begin
            #4;
            if (stall) $display("STALL %0d",cycle);
            if (redirect) $display("REDIRECT %0d",cycle);
            if (retire) begin
                $display("RET %0d %08x %08x %0d %08x",cycle,retire_pc,retire_insn,
                         reg_write ? write_rd : 0,reg_write ? write_data : 0);
                // 'jal x0,0' is a self-loop, used solely as a testbench sentinel.
                if (retire_insn == 32'h0000006f) $finish;
            end
            #1 clk=1;
            #5 clk=0;
        end
        $fatal(1,"timeout waiting for the sentinel");
    end
endmodule
