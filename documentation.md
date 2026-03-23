# Create the documentation.md file with comprehensive content
@"
# OTP Authentication System - Complete Documentation

## Table of Contents
1. [System Overview](#system-overview)
2. [Installation Guide](#installation-guide)
3. [Database Schema](#database-schema)
4. [API Endpoints](#api-endpoints)
5. [Test Cases](#test-cases)
6. [Test Results](#test-results)
7. [Security Features](#security-features)
8. [Troubleshooting Guide](#troubleshooting-guide)

---

## 1. System Overview

### 1.1 Architecture
The OTP Authentication System is built with FastAPI, SQLite, and JWT tokens for secure authentication.

### 1.2 Technology Stack
| Component | Technology | Version |
|-----------|------------|---------|
| Web Framework | FastAPI | 0.104.1 |
| Database | SQLite | 3.x |
| ORM | SQLAlchemy | 2.0.23 |
| Authentication | JWT | 3.3.0 |
| Password Hashing | bcrypt | 4.1.1 |

### 1.3 Features
- ✅ SMS-based OTP Authentication
- ✅ JWT Token Management (Access: 15 min, Refresh: 7 days)
- ✅ Token Rotation on refresh
- ✅ Multi-device Support
- ✅ Session Management
- ✅ OTP Hashing with bcrypt
- ✅ Token Revocation
- ✅ Device Fingerprinting
- ✅ Logout from All Devices

---

## 2. Installation Guide

### 2.1 Prerequisites
- Python 3.8 or higher
- pip package manager

### 2.2 Installation Steps

#### Step 1: Clone/Create Project Directory
```bash
mkdir otp-auth-system
cd otp-auth-system