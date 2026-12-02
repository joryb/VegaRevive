// Import the PCI option-ROM image as 16-bit x86 and seed its documented entry,
// then export one C pseudocode file per function Ghidra discovers.
import java.io.BufferedWriter;
import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.Path;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.mem.MemoryBlock;

public class ExportLegacyRom extends GhidraScript {
    @Override public void run() throws Exception {
        String[] args = getScriptArgs();
        MemoryBlock block = currentProgram.getMemory().getBlock(toAddr("c000:0000"));
        if (block == null || block.getStart().getOffset() != 0xc0000 || block.getSize() != 0xee00) {
            throw new IllegalStateException("Unexpected ROM mapping");
        }
        Address entry = block.getStart().add(3);
        if ("seed".equals(args[0])) {
            currentProgram.getProgramContext().setValue(currentProgram.getRegister("CS"),
                block.getStart(), block.getEnd(), BigInteger.valueOf(0xc000));
            currentProgram.getSymbolTable().addExternalEntryPoint(entry);
            disassemble(entry);
            if (createFunction(entry, "pci_option_rom_entry") == null) {
                throw new IllegalStateException("Could not create the option ROM entry function");
            }
            return;
        }
        Path output = Path.of(args[1]);
        DecompInterface decompiler = new DecompInterface();
        if (!decompiler.openProgram(currentProgram)) {
            throw new IllegalStateException(decompiler.getLastMessage());
        }
        int found = 0;
        int exported = 0;
        try (BufferedWriter manifest = Files.newBufferedWriter(output.resolve("functions.tsv"))) {
            manifest.write("address\trom_offset\tname\tstatus\n");
            FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
            while (functions.hasNext()) {
                monitor.checkCancelled();
                Function f = functions.next();
                Address a = f.getEntryPoint();
                if (!block.contains(a)) continue;
                found++;
                long offset = a.subtract(block.getStart());
                DecompileResults result = decompiler.decompileFunction(f, 25, monitor);
                String status;
                if (result.decompileCompleted() && result.getDecompiledFunction() != null) {
                    Path file = output.resolve(String.format("rom_%04x.c", offset));
                    Files.writeString(file, "/* Ghidra real-mode pseudocode. ROM offset 0x"
                        + Long.toHexString(offset) + " */\n" + result.getDecompiledFunction().getC());
                    exported++;
                    status = "exported";
                } else {
                    status = "failed: " + result.getErrorMessage().replaceAll("[\\t\\r\\n]+", " ");
                }
                manifest.write(a + "\t" + String.format("0x%04x", offset) + "\t"
                    + f.getName() + "\t" + status + "\n");
            }
        } finally {
            decompiler.dispose();
        }
        println("WX9100 legacy ROM: " + found + " discovered, " + exported + " exported");
    }
}
