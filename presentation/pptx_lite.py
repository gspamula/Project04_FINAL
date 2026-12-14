"""A very small .pptx writer (no python-pptx): text boxes, shapes, pictures, tables, lines,
speaker notes. A .pptx is a zip of XML parts; this writes the minimum PowerPoint needs."""
import zipfile
from xml.sax.saxutils import escape

from PIL import Image

EMU = 914400
W_IN, H_IN = 10.0, 6.25
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def e(v):
    return int(round(v * EMU))


def fill(color):
    return f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>' if color else "<a:noFill/>"


def ln(color=None, w=0.0, dash=None, tail=None):
    if not color:
        return "<a:ln><a:noFill/></a:ln>"
    d = f'<a:prstDash val="{dash}"/>' if dash else ""
    t = f'<a:tailEnd type="{tail}" w="med" len="med"/>' if tail else ""
    return f'<a:ln w="{int(w * 12700)}">{fill(color)}{d}{t}</a:ln>'


def run(text, size=18, color="1F2A30", bold=False, italic=False, font="Calibri"):
    return (f'<a:r><a:rPr lang="en-US" sz="{int(size * 100)}" b="{int(bold)}" i="{int(italic)}" dirty="0">'
            f'{fill(color)}<a:latin typeface="{font}"/><a:cs typeface="{font}"/></a:rPr>'
            f'<a:t>{escape(text)}</a:t></a:r>')


def para(runs, align="l", bullet=False, after=0, before=0, line=None, size=18):
    """runs: list of run() strings, or a plain string."""
    if isinstance(runs, str):
        runs = [run(runs, size=size)]
    lnsp = f'<a:lnSpc><a:spcPct val="{int(line * 100000)}"/></a:lnSpc>' if line else ""
    sp = f'<a:spcBef><a:spcPts val="{int(before * 100)}"/></a:spcBef><a:spcAft><a:spcPts val="{int(after * 100)}"/></a:spcAft>'
    if bullet:
        ind = int(size * 0.9 * 12700)
        pp = (f'<a:pPr marL="{ind}" indent="-{ind}" algn="{align}">{lnsp}{sp}'
              f'<a:buFont typeface="Arial"/><a:buChar char="&#8226;"/></a:pPr>')
    else:
        pp = f'<a:pPr algn="{align}">{lnsp}{sp}<a:buNone/></a:pPr>'
    return f'<a:p>{pp}{"".join(runs)}<a:endParaRPr lang="en-US" sz="{int(size * 100)}" dirty="0"/></a:p>'


class Slide:
    def __init__(self, deck, bg="FFFFFF"):
        self.deck, self.bg, self.items, self.rels, self.notes = deck, bg, [], [], ""
        self.nid = 2

    def _id(self):
        self.nid += 1
        return self.nid

    def text(self, x, y, w, h, paras, fill_color=None, anchor="t", inset=0.0, name="Text", line_color=None,
             geom="rect", radius=None):
        if isinstance(paras, str):
            paras = [para(paras)]
        i = self._id()
        av = f'<a:gd name="adj" fmla="val {radius}"/>' if radius is not None else ""
        ins = e(inset)
        self.items.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{escape(name)} {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(w)}" cy="{e(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}"><a:avLst>{av}</a:avLst></a:prstGeom>{fill(fill_color)}{ln(line_color, 1)}</p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{ins}" tIns="{ins}" rIns="{ins}" bIns="{ins}" anchor="{anchor}" rtlCol="0">'
            f'<a:noAutofit/></a:bodyPr><a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>')

    def rect(self, x, y, w, h, color, geom="rect", radius=None, line_color=None, line_w=1, name="Shape", rot=0):
        i = self._id()
        av = f'<a:gd name="adj" fmla="val {radius}"/>' if radius is not None else ""
        r = f' rot="{int(rot * 60000)}"' if rot else ""
        self.items.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{escape(name)} {i}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm{r}><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(w)}" cy="{e(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}"><a:avLst>{av}</a:avLst></a:prstGeom>{fill(color)}{ln(line_color, line_w)}</p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>')

    def line(self, x1, y1, x2, y2, color, w=1.5, dash=None, arrow=False):
        i = self._id()
        x, y = min(x1, x2), min(y1, y2)
        flip = (' flipH="1"' if x2 < x1 else "") + (' flipV="1"' if y2 < y1 else "")
        self.items.append(
            f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{i}" name="Line {i}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
            f'<p:spPr><a:xfrm{flip}><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(abs(x2 - x1))}" cy="{e(abs(y2 - y1))}"/></a:xfrm>'
            f'<a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>{ln(color, w, dash, "triangle" if arrow else None)}</p:spPr></p:cxnSp>')

    def image(self, path, x, y, w, h, mode="contain", descr="", crop=None):
        """mode contain: fit inside the box; cover: fill the box, cropping. crop=(l,t,r,b) fractions first."""
        rid = self.deck.add_media(self, path)
        iw, ih = Image.open(path).size
        l, t, r, b = crop or (0, 0, 0, 0)
        iw2, ih2 = iw * (1 - l - r), ih * (1 - t - b)
        if mode == "contain":
            s = min(w / iw2, h / ih2)
            nw, nh = iw2 * s, ih2 * s
            x, y, w, h = x + (w - nw) / 2, y + (h - nh) / 2, nw, nh
        else:
            box, img = w / h, iw2 / ih2
            if img > box:      # too wide: crop sides
                extra = (1 - box / img) * (1 - l - r) / 2
                l, r = l + extra, r + extra
            else:
                extra = (1 - img / box) * (1 - t - b) / 2
                t, b = t + extra, b + extra
        src = f'<a:srcRect l="{int(l * 1e5)}" t="{int(t * 1e5)}" r="{int(r * 1e5)}" b="{int(b * 1e5)}"/>'
        i = self._id()
        self.items.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{i}" name="Picture {i}" descr="{escape(descr, {chr(34): "&quot;"})}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/>{src}<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(w)}" cy="{e(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
        return x, y, w, h

    def video(self, path, poster, x, y, w, h, descr=""):
        """Embedded video (PowerPoint 2010+). Click it in the slideshow to play. poster: image shown before playing."""
        pid = self.deck.add_media(self, poster)
        name = f"media{len(self.deck.media) + 1}.{path.rsplit('.', 1)[1].lower()}"
        self.deck.media.append((name, path))
        mid, vid = f"rId{len(self.rels) + 3}", f"rId{len(self.rels) + 4}"
        self.rels += [(mid, "http://schemas.microsoft.com/office/2007/relationships/media", f"../media/{name}"),
                      (vid, f"{REL}/video", f"../media/{name}")]
        i = self._id()
        self.items.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{i}" name="Video {i}" descr="{escape(descr, {chr(34): "&quot;"})}">'
            f'<a:hlinkClick r:id="" action="ppaction://media"/></p:cNvPr>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
            f'<p:nvPr><a:videoFile r:link="{vid}"/><p:extLst><p:ext uri="{{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}}">'
            f'<p14:media xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" r:embed="{mid}"/></p:ext></p:extLst></p:nvPr></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{pid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(w)}" cy="{e(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')

    def table(self, x, y, col_w, row_h, rows, size=16, font="Calibri", color="1F2A30", header_fill="1F2A30",
              header_color="FFFFFF", cell_fills=None, bold_cells=None, align=None, rule="C9CFD3", band=None):
        """rows: list of lists of str; first row is the header. cell_fills[(r,c)] = hex."""
        i = self._id()
        cell_fills, bold_cells, align = cell_fills or {}, bold_cells or set(), align or {}
        grid = "".join(f'<a:gridCol w="{e(cw)}"/>' for cw in col_w)
        trs = []
        for ri, row in enumerate(rows):
            tcs = []
            for ci, val in enumerate(row):
                hdr = ri == 0
                c = header_color if hdr else color
                f = header_fill if hdr else cell_fills.get((ri, ci), band if (band and ri % 2 == 0) else None)
                if isinstance(val, tuple):
                    val, c = val
                b = hdr or (ri, ci) in bold_cells
                a = align.get(ci, "l")
                no = '<a:noFill/>'
                bottom = f'<a:lnB w="9525">{fill(rule)}</a:lnB>' if not hdr else f'<a:lnB w="0">{no}</a:lnB>'
                tcs.append(
                    f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>{para([run(val, size, c, b, font=font)], align=a, size=size)}</a:txBody>'
                    f'<a:tcPr marL="{e(0.12)}" marR="{e(0.12)}" marT="{e(0.05)}" marB="{e(0.05)}" anchor="ctr">'
                    f'<a:lnL w="0">{no}</a:lnL><a:lnR w="0">{no}</a:lnR><a:lnT w="0">{no}</a:lnT>{bottom}'
                    f'{fill(f)}</a:tcPr></a:tc>')
            trs.append(f'<a:tr h="{e(row_h)}">{"".join(tcs)}</a:tr>')
        self.items.append(
            f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{i}" name="Table {i}"/>'
            f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(sum(col_w))}" cy="{e(row_h * len(rows))}"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            f'<a:tbl><a:tblPr firstRow="1"/><a:tblGrid>{grid}</a:tblGrid>{"".join(trs)}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>')

    def xml(self):
        return (f'{HEAD}<p:sld {NS}><p:cSld><p:bg><p:bgPr>{fill(self.bg)}<a:effectLst/></p:bgPr></p:bg><p:spTree>'
                '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
                f'{"".join(self.items)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')


GRP = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
       '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')
CLRMAP = ('bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" '
          'accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"')


def theme(name, colors, head="Cambria", body="Calibri"):
    c = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in colors)
    fonts = lambda f: f'<a:latin typeface="{f}"/><a:ea typeface=""/><a:cs typeface=""/>'
    solid = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    lnx = lambda w: f'<a:ln w="{w}">{solid}</a:ln>'
    return (f'{HEAD}<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="{name}"><a:themeElements>'
            f'<a:clrScheme name="{name}">{c}</a:clrScheme>'
            f'<a:fontScheme name="{name}"><a:majorFont>{fonts(head)}</a:majorFont><a:minorFont>{fonts(body)}</a:minorFont></a:fontScheme>'
            f'<a:fmtScheme name="{name}"><a:fillStyleLst>{solid * 3}</a:fillStyleLst>'
            f'<a:lnStyleLst>{lnx(6350)}{lnx(12700)}{lnx(19050)}</a:lnStyleLst>'
            f'<a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst>'
            f'<a:bgFillStyleLst>{solid * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


class Deck:
    def __init__(self, title, colors):
        self.title, self.colors, self.slides, self.media = title, colors, [], []

    def slide(self, bg="FFFFFF"):
        s = Slide(self, bg)
        self.slides.append(s)
        return s

    def add_media(self, slide, path):
        ext = path.rsplit(".", 1)[1].lower().replace("jpg", "jpeg")
        name = f"image{len(self.media) + 1}.{ext}"
        self.media.append((name, path))
        rid = f"rId{len(slide.rels) + 3}"          # rId1 layout, rId2 notes
        slide.rels.append((rid, f"{REL}/image", f"../media/{name}"))
        return rid

    def save(self, out):
        n = len(self.slides)
        z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
        w = z.writestr
        ov = lambda part, ct: f'<Override PartName="/{part}" ContentType="application/vnd.openxmlformats-officedocument.{ct}"/>'
        pml = "presentationml"
        over = [ov("ppt/presentation.xml", f"{pml}.presentation.main+xml"),
                ov("ppt/slideMasters/slideMaster1.xml", f"{pml}.slideMaster+xml"),
                ov("ppt/slideLayouts/slideLayout1.xml", f"{pml}.slideLayout+xml"),
                ov("ppt/notesMasters/notesMaster1.xml", f"{pml}.notesMaster+xml"),
                ov("ppt/theme/theme1.xml", "theme+xml"), ov("ppt/theme/theme2.xml", "theme+xml"),
                ov("ppt/presProps.xml", f"{pml}.presProps+xml"), ov("ppt/viewProps.xml", f"{pml}.viewProps+xml"),
                ov("ppt/tableStyles.xml", f"{pml}.tableStyles+xml"),
                '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
                ov("docProps/app.xml", "extended-properties+xml")]
        for k in range(1, n + 1):
            over += [ov(f"ppt/slides/slide{k}.xml", f"{pml}.slide+xml"), ov(f"ppt/notesSlides/notesSlide{k}.xml", f"{pml}.notesSlide+xml")]
        w("[Content_Types].xml", f'{HEAD}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
          f'<Default Extension="jpeg" ContentType="image/jpeg"/><Default Extension="mp4" ContentType="video/mp4"/>'
          f'{"".join(over)}</Types>')

        def rels(items):
            return (f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    + "".join(f'<Relationship Id="{i}" Type="{t}" Target="{g}"/>' for i, t, g in items) + "</Relationships>")
        pk = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
        w("_rels/.rels", rels([("rId1", f"{REL}/officeDocument", "ppt/presentation.xml"), ("rId2", pk, "docProps/core.xml"),
                               ("rId3", f"{REL}/extended-properties", "docProps/app.xml")]))
        w("docProps/core.xml", f'{HEAD}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
          'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>' + escape(self.title) + '</dc:title></cp:coreProperties>')
        w("docProps/app.xml", f'{HEAD}<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
          f'<Application>Microsoft Office PowerPoint</Application><Slides>{n}</Slides></Properties>')

        prels = [("rId1", f"{REL}/slideMaster", "slideMasters/slideMaster1.xml")]
        prels += [(f"rId{k + 1}", f"{REL}/slide", f"slides/slide{k}.xml") for k in range(1, n + 1)]
        prels += [(f"rId{n + 2}", f"{REL}/notesMaster", "notesMasters/notesMaster1.xml"),
                  (f"rId{n + 3}", f"{REL}/theme", "theme/theme1.xml"),
                  (f"rId{n + 4}", f"{REL}/presProps", "presProps.xml"),
                  (f"rId{n + 5}", f"{REL}/viewProps", "viewProps.xml"),
                  (f"rId{n + 6}", f"{REL}/tableStyles", "tableStyles.xml")]
        w("ppt/_rels/presentation.xml.rels", rels(prels))
        sld = "".join(f'<p:sldId id="{255 + k}" r:id="rId{k + 1}"/>' for k in range(1, n + 1))
        w("ppt/presentation.xml", f'{HEAD}<p:presentation {NS} saveSubsetFonts="1">'
          '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
          f'<p:notesMasterIdLst><p:notesMasterId r:id="rId{n + 2}"/></p:notesMasterIdLst>'
          f'<p:sldIdLst>{sld}</p:sldIdLst><p:sldSz cx="9144000" cy="5715000"/><p:notesSz cx="6858000" cy="9144000"/>'
          '</p:presentation>')
        w("ppt/presProps.xml", f'{HEAD}<p:presentationPr {NS}/>')
        w("ppt/viewProps.xml", f'{HEAD}<p:viewPr {NS}><p:normalViewPr><p:restoredLeft sz="15620"/><p:restoredTop sz="80000"/></p:normalViewPr></p:viewPr>')
        w("ppt/tableStyles.xml", f'{HEAD}<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="{{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}}"/>')
        w("ppt/theme/theme1.xml", theme(self.title[:30], self.colors))
        w("ppt/theme/theme2.xml", theme("Notes", self.colors))
        w("ppt/slideMasters/slideMaster1.xml",
          f'{HEAD}<p:sldMaster {NS}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>{GRP}</p:spTree></p:cSld>'
          f'<p:clrMap {CLRMAP}/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
          '<p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>')
        w("ppt/slideMasters/_rels/slideMaster1.xml.rels", rels([("rId1", f"{REL}/slideLayout", "../slideLayouts/slideLayout1.xml"),
                                                                 ("rId2", f"{REL}/theme", "../theme/theme1.xml")]))
        w("ppt/slideLayouts/slideLayout1.xml", f'{HEAD}<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>{GRP}</p:spTree></p:cSld>'
          '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')
        w("ppt/slideLayouts/_rels/slideLayout1.xml.rels", rels([("rId1", f"{REL}/slideMaster", "../slideMasters/slideMaster1.xml")]))
        body_ph = lambda text: (
            '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="685800" y="4400550"/>'
            '<a:ext cx="5486400" cy="3600450"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/>{text}</p:txBody></p:sp>')
        w("ppt/notesMasters/notesMaster1.xml", f'{HEAD}<p:notesMaster {NS}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>'
          f'<p:spTree>{GRP}{body_ph("<a:p><a:endParaRPr lang=\"en-US\"/></a:p>")}</p:spTree></p:cSld><p:clrMap {CLRMAP}/></p:notesMaster>')
        w("ppt/notesMasters/_rels/notesMaster1.xml.rels", rels([("rId1", f"{REL}/theme", "../theme/theme2.xml")]))
        for k, s in enumerate(self.slides, 1):
            w(f"ppt/slides/slide{k}.xml", s.xml())
            w(f"ppt/slides/_rels/slide{k}.xml.rels", rels([("rId1", f"{REL}/slideLayout", "../slideLayouts/slideLayout1.xml"),
                                                           ("rId2", f"{REL}/notesSlide", f"../notesSlides/notesSlide{k}.xml")] + s.rels))
            notes = "".join(para([run(t, 16, "1F2A30", font="Helvetica")], size=16) for t in (s.notes or " ").split("\n"))
            w(f"ppt/notesSlides/notesSlide{k}.xml", f'{HEAD}<p:notes {NS}><p:cSld><p:spTree>{GRP}{body_ph(notes)}</p:spTree></p:cSld>'
              '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>')
            w(f"ppt/notesSlides/_rels/notesSlide{k}.xml.rels", rels([("rId1", f"{REL}/notesMaster", "../notesMasters/notesMaster1.xml"),
                                                                     ("rId2", f"{REL}/slide", f"../slides/slide{k}.xml")]))
        for name, path in self.media:
            z.write(path, f"ppt/media/{name}")
        z.close()
