// Local OCR + face detection with the engines built into Windows (nothing installed, nothing uploaded).
// winvision.exe <list.txt> <out.jsonl>   list: one image path per line. Boxes are normalised 0..1 (x,y,w,h).
using System; using System.IO; using System.Text; using System.Globalization; using System.Threading.Tasks; using System.Collections.Generic;
using Windows.Media.Ocr; using Windows.Graphics.Imaging; using Windows.Media.FaceAnalysis; using Windows.Foundation; using Windows.Storage;
class P {
  static T W8<T>(IAsyncOperation<T> op) { var ev = new System.Threading.ManualResetEventSlim(op.Status != AsyncStatus.Started); if (op.Status == AsyncStatus.Started) op.Completed = (o, st) => ev.Set(); ev.Wait(); return op.GetResults(); }
  static string N(double d) { return d.ToString("0.####", CultureInfo.InvariantCulture); }
  static string Esc(string s) { var b = new StringBuilder(); foreach (char c in s) { if (c == '"' || c == '\\') b.Append('\\').Append(c); else if (c < 32) b.Append(' '); else b.Append(c); } return b.ToString(); }
  static void Main(string[] a) {
    var ocr = OcrEngine.TryCreateFromLanguage(new Windows.Globalization.Language("en-US"));
    var fd = W8(FaceDetector.CreateAsync());
    using (var w = new StreamWriter(a[1], false, new UTF8Encoding(false)))
    foreach (var path in File.ReadAllLines(a[0])) {
      if (path.Trim() == "") continue;
      try {
        var file = W8(StorageFile.GetFileFromPathAsync(path)); using (var fs = W8(file.OpenAsync(FileAccessMode.Read))) {
          var dec = W8(BitmapDecoder.CreateAsync(fs));
          var bmp = W8(dec.GetSoftwareBitmapAsync(BitmapPixelFormat.Bgra8, BitmapAlphaMode.Premultiplied));
          double W = bmp.PixelWidth, H = bmp.PixelHeight;
          var res = W8(ocr.RecognizeAsync(bmp));
          var gray = SoftwareBitmap.Convert(bmp, BitmapPixelFormat.Gray8);
          var faces = W8(fd.DetectFacesAsync(gray));
          var sb = new StringBuilder("{\"f\":\"" + Esc(Path.GetFileName(path)) + "\",\"faces\":[");
          int i = 0; foreach (var f in faces) { var r = f.FaceBox; sb.Append(i++ > 0 ? "," : "").Append("[" + N(r.X / W) + "," + N(r.Y / H) + "," + N(r.Width / W) + "," + N(r.Height / H) + "]"); }
          sb.Append("],\"lines\":["); i = 0;
          foreach (var l in res.Lines) { sb.Append(i++ > 0 ? "," : "").Append("["); int j = 0;
            foreach (var x in l.Words) { var r = x.BoundingRect; sb.Append(j++ > 0 ? "," : "").Append("[\"" + Esc(x.Text) + "\"," + N(r.X / W) + "," + N(r.Y / H) + "," + N(r.Width / W) + "," + N(r.Height / H) + "]"); }
            sb.Append("]"); }
          sb.Append("]}"); w.WriteLine(sb.ToString());
        }
      } catch (Exception e) { w.WriteLine("{\"f\":\"" + Esc(Path.GetFileName(path)) + "\",\"error\":\"" + Esc(e.Message) + "\"}"); }
    }
  }
}
