# shikigor 0.3 · English guide

Read and write Igor Pro data in Shiki. The core runs without Igor Pro or Python. [Explore an experiment](viewer.md) or [convert one wave](convert.md) locally in your browser. Both pages use the Shiki JavaScript build.

## First exchange

Install [Shiki 0.14.3](https://github.com/ks250206/shiki-lang/releases/tag/v0.14.3) and put the executable on PATH.

~~~sh
git clone https://github.com/ks250206/shikigor
cd shikigor/examples/exchange
shiki run . --frontend stage0 --policy policy.json
~~~

The example creates [current.ibw](samples/current.ibw), [current.itx](samples/current.itx) and [run.pxp](samples/run.pxp). The example policy grants read and create access under the working directory. Use a fresh output directory when repeating a run. In an adjacent project run `shiki add shikigor --path ../shikigor`.

~~~text
import shikigor.wave as w
import shikigor.ops as ops
import shikigor.ibw as ibw

async fn main() -> Result[Unit, String] effects { Async, FileSystem } {
  let x = (await ibw.load("current.ibw"))?
  let interval = ops.slice(x, 0, 1, 3, 1)?
  await ibw.save("slice.ibw", interval)
}
~~~

## Data model

The first dimension varies fastest. For a 3 × 2 wave, index [1,1] maps to flat offset 4. Axis coordinates are origin plus index times step. The first label describes the entire axis. Wave kind 0 uses text, 128 uses signed, 192 uses unsigned, other supported types use real and optionally imag. The default is double precision. See the [type table](binary.md).

| Module | Use |
| --- | --- |
| ibw | Versions 1, 2, 3, 5 and long names in 7, either byte order. encode selects v5 or v7. Use replace_note and replace_values on the original bytes to retain unknown fields. |
| itx | Multiple waves, multidimensional data, scaling, labels, notes and formulas. inspect retains source and opaque X commands. decode rejects unknown commands. |
| packed, variables | Decode packed records, extract waves with folder paths, inspect variables. Preserve raw records to keep private data. |
| notebook | Read IFN and IHF v1/v2, create a UTF-8 notebook with topics, inspect rulers and runs, edit fixed-width paragraph text. [Local viewer](notebook.md). |
| document, procedure | UTF-8, Shift_JIS, Windows-1252, MacRoman and Latin-1. Static IPF and recreation script outlines. No code execution. |
| ops, bridge | Slicing, coordinate selection, interpolation, transpose, reshape, concatenation, unit conversion, addition, timestamps and notes. Exchange numeric data with NDArray, 2D Tensor, DataFrame and the optional jiku adapter. |
| stream | Index record headers, read selected numeric ranges and copy bytes with bounded buffers. Use Interpreter or Native for random access. |

## Large files and scientific formats

From the repository root, install the optional Python 3.10+ tools. Use fresh paths for outputs.

~~~sh
python -m pip install '.[science]'
shikigor tree docs/samples/lab.pxp
shikigor extract docs/samples/lab.pxp waves
shikigor convert waves/000001.ibw transient.npy
shikigor plot transient.npy signal.svg
shikigor unpack docs/samples/lab.pxp parts
shikigor pack parts restored.pxp
shikigor validate restored.pxp
~~~

Use info for headers and script outlines, slice for row ranges, diff for numeric waves, bundle to collect relative project references, and repair to extract intact waves before a broken record boundary. Numeric CSV/TSV, NPY, HDF5 and NetCDF exchange does not preserve Igor metadata. CSV/TSV loads real values as doubles. ITX conversion uses Shiki and accepts one wave. Keep the original files.

## Notebooks and window restoration

~~~sh
shikigor tree docs/samples/compiled.ihf
shikigor edit docs/samples/log.ifn edited.ifn --paragraph 1 --text "Reading: 25"
shikigor render docs/samples/session.pxp session.html
~~~

The editor preserves byte counts, control characters and UTF-8 boundaries. The static [HTML example](https://ks250206.github.io/shikigor/samples/session.html) uses selected graph, table, layout and panel commands. Annotations, embedded objects, external references and arbitrary macros may require Igor. The original scripts are included as escaped text. For trusted files only, run `shikigor native experiment.pxp --app PATH_TO_IGOR --trust` to open a copy in Igor Pro. This can execute code. The reported process ID confirms dispatch only.

## Compatibility

The [test suite](https://github.com/ks250206/shikigor/actions) covers independent readers and writers, randomized numeric arrays and browser checks. The [validation report](restore.md) includes 652 files from the Igor 9.05 distribution. We tested IBW, ITX, PXP, IPF, IFN and IHF with Igor Pro 10.05 for Windows under Wine. All 13,696 samples in lab.pxp survived a save and reload. Wine crashes occurred after help compilation with a maximized child window and during experiment switching. Use copies, a normal window and a fresh process. Native Windows and macOS application testing is outstanding.
