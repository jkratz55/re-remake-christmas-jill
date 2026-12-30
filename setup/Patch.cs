using System;
using System.IO;
using System.IO.Compression;

namespace JillChristmas
{
    // A patch is a gzip stream of JDP1, the result length, and one record per
    // aligned archive block. Each record is a source offset, length, and byte
    // differences modulo 256. Integers are little-endian. No paths in the data.
    public static class Patch
    {
        public static void Apply(string source, string patch, string destination)
        {
            byte[] input = File.ReadAllBytes(source);
            using (var stream = File.OpenRead(patch))
            using (var gzip = new GZipStream(stream, CompressionMode.Decompress))
            using (var reader = new BinaryReader(gzip))
            {
                if (reader.ReadUInt32() != 0x3150444A) throw new InvalidDataException("Invalid JDP1 signature.");
                int size = reader.ReadInt32();
                if (size <= 0 || size > 16 * 1024 * 1024) throw new InvalidDataException("Invalid output length.");
                byte[] result = new byte[size];
                int pos = 0;
                while (pos < size)
                {
                    int offset = reader.ReadInt32();
                    int count = reader.ReadInt32();
                    if (offset < 0 || count <= 0 || count > size - pos || offset > input.Length - count)
                        throw new InvalidDataException("Invalid patch block.");
                    byte[] diff = reader.ReadBytes(count);
                    if (diff.Length != count) throw new EndOfStreamException();
                    for (int i = 0; i < count; ++i)
                        result[pos++] = unchecked((byte)(input[offset+i] + diff[i]));
                }
                if (gzip.ReadByte() != -1) throw new InvalidDataException("Unexpected trailing data.");
                using (var output = new FileStream(destination, FileMode.CreateNew, FileAccess.Write))
                {
                    output.Write(result, 0, result.Length);
                    output.Flush(true);
                }
            }
        }
    }
}
