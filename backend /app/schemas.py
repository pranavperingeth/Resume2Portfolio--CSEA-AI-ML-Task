
from pydantic import BaseModel, Field




class UploadResponse(BaseModel):
    resume: Resume
    html: str
    css: str
    warnings: list[str] = []


class ChatRequest(BaseModel):
    html: str
    css: str
    instruction: str


class ChatResponse(BaseModel):
    html: str
    css: str
    warnings: list[str] = []


class DownloadRequest(BaseModel):
    html: str
    css: str


class Contact(BaseModel):
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin: str | None = None
    github: str | None = None
    website: str | None = None


class Education(BaseModel):
    institution: str
    degree: str | None = None
    field: str | None = None
    start: str | None = None
    end: str | None = None
    grade: str | None = None


class Experience(BaseModel):
    company: str
    role: str | None = None
    location: str | None = None
    start: str | None = None
    end: str | None = None
    highlights: list[str] = Field(default_factory=list)


class Project(BaseModel):
    title: str
    description: str | None = None
    tech: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)


class Certification(BaseModel):
    name: str
    issuer: str | None = None
    date: str | None = None


class Resume(BaseModel):
    name: str
    headline: str | None = None
    summary: str | None = None
    contact: Contact = Field(default_factory=Contact)
    education: list[Education] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)