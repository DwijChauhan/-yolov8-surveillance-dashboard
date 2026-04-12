param(
    [string]$Path = "C:\Users\patel\Downloads\PATEL_ANSH_KULDIPKUMAR_Industrial_Internship_Report_CVMU_project_focused.docx"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Get-ParagraphText {
    param($Paragraph)
    return (($Paragraph.Range.Text) -replace "[`r`a]", "").Trim()
}

function Find-ParagraphIndex {
    param(
        $Document,
        [string]$Text,
        [int]$Occurrence = 1,
        [int]$StartIndex = 1
    )

    $count = 0
    for ($i = $StartIndex; $i -le $Document.Paragraphs.Count; $i++) {
        if ((Get-ParagraphText -Paragraph $Document.Paragraphs.Item($i)) -eq $Text) {
            $count++
            if ($count -eq $Occurrence) {
                return $i
            }
        }
    }

    throw "Paragraph not found: $Text (occurrence $Occurrence)"
}

function Clear-Between {
    param(
        $Document,
        [int]$StartIndex,
        [int]$EndIndex
    )

    if ($EndIndex -le ($StartIndex + 1)) {
        return
    }

    $start = $Document.Paragraphs.Item($StartIndex + 1).Range.Start
    $end = $Document.Paragraphs.Item($EndIndex).Range.Start
    $Document.Range($start, $end).Delete() | Out-Null
}

function Set-EntryTabStop {
    param($Selection, $Word)
    $Selection.ParagraphFormat.LeftIndent = 0
    $Selection.ParagraphFormat.FirstLineIndent = 0
    $Selection.ParagraphFormat.SpaceAfter = 0
    $Selection.ParagraphFormat.TabStops.ClearAll()
    $null = $Selection.ParagraphFormat.TabStops.Add($Word.InchesToPoints(6.1), 2, 1)
}

function Insert-Entries {
    param(
        $Word,
        $Document,
        [int]$InsertIndex,
        [object[]]$Entries
    )

    $selection = $Word.Selection
    $selection.SetRange($Document.Paragraphs.Item($InsertIndex).Range.End, $Document.Paragraphs.Item($InsertIndex).Range.End)
    $selection.Style = $Document.Styles.Item("Normal")
    Set-EntryTabStop -Selection $selection -Word $Word

    foreach ($entry in $Entries) {
        $selection.TypeText($entry.Text)
        $selection.TypeText("`t")
        $selection.TypeText([string]$entry.Page)
        $selection.TypeParagraph()
        Set-EntryTabStop -Selection $selection -Word $Word
    }
}

function Build-EntryList {
    param(
        $Document,
        [string[]]$Labels
    )

    $entries = New-Object System.Collections.Generic.List[object]
    foreach ($label in $Labels) {
        $page = $Document.Paragraphs.Item((Find-ParagraphIndex -Document $Document -Text $label)).Range.Information(3)
        $entries.Add([pscustomobject]@{
            Text = $label
            Page = $page
        })
    }
    return $entries
}

$word = $null
try {
    $word = [System.Runtime.InteropServices.Marshal]::GetActiveObject("Word.Application")
} catch {
    $word = New-Object -ComObject Word.Application
}

$word.Visible = $true
$word.DisplayAlerts = 0

$doc = $null
foreach ($openDoc in @($word.Documents)) {
    if ($openDoc.FullName -eq $Path) {
        $doc = $openDoc
        break
    }
}
if (-not $doc) {
    $doc = $word.Documents.Open($Path, $false, $false)
}

$doc.Activate()
$doc.Repaginate()

$tocHeading = Find-ParagraphIndex -Document $doc -Text "TABLE OF CONTENTS" -Occurrence 1
$chapter1Actual = Find-ParagraphIndex -Document $doc -Text "CHAPTER 1 OVERVIEW OF THE COMPANY" -Occurrence 1 -StartIndex ($tocHeading + 1)
Clear-Between -Document $doc -StartIndex $tocHeading -EndIndex $chapter1Actual

$lofHeading = Find-ParagraphIndex -Document $doc -Text "LIST OF FIGURES" -Occurrence 1
$lotHeading = Find-ParagraphIndex -Document $doc -Text "LIST OF TABLES" -Occurrence 1
Clear-Between -Document $doc -StartIndex $lofHeading -EndIndex $lotHeading

$lotHeading = Find-ParagraphIndex -Document $doc -Text "LIST OF TABLES" -Occurrence 1
$abbrHeading = Find-ParagraphIndex -Document $doc -Text "LIST OF ABBREVIATIONS" -Occurrence 1
Clear-Between -Document $doc -StartIndex $lotHeading -EndIndex $abbrHeading

$doc.Repaginate()

$figureLabels = @(
    "Fig. 5.1   CogniFlow-AI Functional Architecture",
    "Fig. 5.2   Surveillance Detection, Tracking and Alert Architecture",
    "Fig. 5.3   CogniFlow-AI Data Flow and Processing Pipeline",
    "Fig. 5.4   Real-Time Detection and Tracking Data Flow",
    "Fig. 5.5   CogniFlow-AI Page Navigation Structure",
    "Fig. 5.6   Surveillance Dashboard Layout and Control Panel",
    "Fig. 5.7   CogniFlow-AI Storage and Entity Relationship Diagram",
    "Fig. B.1   CogniFlow-AI Home Page Screenshot",
    "Fig. B.2   CogniFlow-AI Working Module Screenshot",
    "Fig. B.3   Real-Time Surveillance Dashboard Screenshot"
)

$tableLabels = @(
    "Table 2.1   Technology Stack Used During Internship",
    "Table 3.1   Phase-Wise Internship Activity Summary",
    "Table 4.1   Feasibility Analysis of Proposed Systems",
    "Table 5.1   Major Design Modules and Responsibilities",
    "Table 6.1   CogniFlow-AI Implementation Modules and Functions",
    "Table 6.2   Surveillance System Implementation Modules and Functions",
    "Table 7.1   Functional and Integration Test Cases",
    "Table A.1   Weekly Internship Activity Consolidation"
)

$tocLabels = @(
    "INDUSTRIAL INTERNSHIP REPORT",
    "COLLEGE CERTIFICATE",
    "COMPANY CERTIFICATE",
    "DECLARATION",
    "ACKNOWLEDGEMENT",
    "ABSTRACT",
    "LIST OF FIGURES",
    "LIST OF TABLES",
    "LIST OF ABBREVIATIONS",
    "TABLE OF CONTENTS",
    "CHAPTER 1 OVERVIEW OF THE COMPANY",
    "1.1 HISTORY OF ORGANIZATION",
    "1.2 SCOPE OF WORK",
    "1.3 ORGANIZATION STRUCTURE",
    "1.4 WORK ENVIRONMENT",
    "CHAPTER 2 OVERVIEW OF DEPARTMENTS / WORK PROCESS",
    "2.1 DESCRIPTION OF WORK DONE IN INTERNSHIP",
    "2.2 TECHNOLOGIES USED",
    "2.3 WORKFLOW / PROCESS EXPLANATION",
    "2.4 ENGINEERING PRACTICES FOLLOWED",
    "CHAPTER 3 INTRODUCTION TO INTERNSHIP / PROJECT",
    "3.1 INTERNSHIP SUMMARY",
    "3.2 PURPOSE",
    "3.3 OBJECTIVE",
    "3.4 SCOPE",
    "3.5 TECHNOLOGIES USED",
    "3.6 PLANNING AND DEVELOPMENT APPROACH",
    "CHAPTER 4 SYSTEM ANALYSIS",
    "4.1 CURRENT SYSTEM (MANUAL / TRADITIONAL)",
    "4.2 PROBLEMS IN EXISTING SYSTEM",
    "4.3 NEED FOR NEW SYSTEM",
    "4.4 FEASIBILITY ANALYSIS",
    "4.5 PROPOSED SYSTEM EXPLANATION",
    "4.6 FEATURES OF SYSTEM",
    "CHAPTER 5 SYSTEM DESIGN",
    "5.1 ARCHITECTURE DESIGN",
    "5.2 DATA FLOW / PIPELINE",
    "5.3 UI DESIGN",
    "5.4 MODULE BREAKDOWN",
    "CHAPTER 6 IMPLEMENTATION",
    "6.1 PROJECT 1: COGNIFLOW-AI",
    "6.2 NLP PIPELINE AND LLM INTEGRATION",
    "6.3 OUTPUT RESULTS OF PROJECT 1",
    "6.4 PROJECT 2: OBJECT DETECTION SYSTEM",
    "6.5 RESULTS AND OUTPUTS OF PROJECT 2",
    "CHAPTER 7 TESTING",
    "7.1 TESTING APPROACH",
    "7.2 EXPECTED VS ACTUAL OUTPUT",
    "7.3 PERFORMANCE EVALUATION",
    "7.4 TESTING LIMITATIONS",
    "CHAPTER 8 CONCLUSION AND DISCUSSION",
    "8.1 OVERALL INTERNSHIP EXPERIENCE",
    "8.2 SKILLS DEVELOPED",
    "8.3 PROBLEMS FACED AND SOLUTIONS",
    "8.4 FUTURE IMPROVEMENTS",
    "REFERENCES",
    "APPENDIX",
    "APPENDIX A WEEKLY INTERNSHIP ACTIVITY SUMMARY",
    "APPENDIX B WEBSITE AND DASHBOARD SCREENSHOTS"
)

$figureEntries = Build-EntryList -Document $doc -Labels $figureLabels
$tableEntries = Build-EntryList -Document $doc -Labels $tableLabels
$tocEntries = Build-EntryList -Document $doc -Labels $tocLabels

$lofHeading = Find-ParagraphIndex -Document $doc -Text "LIST OF FIGURES" -Occurrence 1
$lotHeading = Find-ParagraphIndex -Document $doc -Text "LIST OF TABLES" -Occurrence 1
$tocHeading = Find-ParagraphIndex -Document $doc -Text "TABLE OF CONTENTS" -Occurrence 1

Insert-Entries -Word $word -Document $doc -InsertIndex $lofHeading -Entries $figureEntries
Insert-Entries -Word $word -Document $doc -InsertIndex $lotHeading -Entries $tableEntries
Insert-Entries -Word $word -Document $doc -InsertIndex $tocHeading -Entries $tocEntries

$doc.Repaginate()
$doc.Save()

Write-Output "Front matter rebuilt: $Path"
