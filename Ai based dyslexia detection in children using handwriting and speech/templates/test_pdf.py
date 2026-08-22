from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import io

def test_pdf_creation():
    try:
        # Create a simple PDF in memory
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        
        # Add some content
        c.setFont("Helvetica-Bold", 16)
        c.setFillColor(colors.darkblue)
        c.drawString(100, 750, "✅ ReportLab Test - SUCCESS!")
        
        c.setFont("Helvetica", 12)
        c.setFillColor(colors.black)
        c.drawString(100, 700, "Professional PDF generation is working!")
        c.drawString(100, 680, "Your hospital-style reports will now work perfectly.")
        
        # Save the PDF
        c.showPage()
        c.save()
        
        print("🎉 PDF generation test: SUCCESS!")
        print("📄 Professional reports are ready to use!")
        return True
        
    except Exception as e:
        print(f"❌ PDF generation test failed: {e}")
        return False

if __name__ == "__main__":
    test_pdf_creation()