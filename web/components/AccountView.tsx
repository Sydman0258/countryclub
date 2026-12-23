"use client";

import Link from "next/link";
import { useState } from "react";
import { changePassword, resetCsrf, updateProfile } from "@/lib/api";
import { today } from "@/lib/format";
import { useAuth } from "./AuthProvider";

export function AccountView() {
  const { user, ready, setUser } = useAuth();
  const [saved, setSaved] = useState("");
  const [pass, setPass] = useState("");
  const [preview, setPreview] = useState("");

  if (!ready) return <div className="wrap acct"><div className="sk sk--w60" /></div>;
  if (!user)
    return (
      <div className="wrap acct">
        <div className="empty">
          <h1 className="h3">Sign in to see your account</h1>
          <Link className="btn btn--primary" href="/signin?next=/account">Sign in</Link>
        </div>
      </div>
    );

  const why = (e: unknown) => (e instanceof Error ? e.message : "That didn’t save. Try again.");

  return (
    <div className="acct">
      <div className="acct__banner">
        <img src="/images/villapageimage.jpeg" alt="" />
      </div>
      <div className="wrap acct__in">
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const body = new FormData(e.currentTarget);
            if (!(body.get("profile_image") as File).size) body.delete("profile_image");
            if (!body.get("date_of_birth")) body.delete("date_of_birth");
            try {
              setUser(await updateProfile(body));
              setSaved("Profile saved.");
            } catch (err) {
              setSaved(why(err));
            }
          }}
        >
          <img className="acct__face" src={preview || user.photo || "/crest.svg"} alt="Your profile photo" />
          <h1 className="h3">{user.email}</h1>
          <label className="fld fld--block">
            <span className="fld__l">Photo</span>
            <input type="file" name="profile_image" accept="image/*" onChange={(e) => e.target.files?.[0] && setPreview(URL.createObjectURL(e.target.files[0]))} />
          </label>
          <label className="fld fld--block"><span className="fld__l">First name</span><input name="first_name" defaultValue={user.firstName} /></label>
          <label className="fld fld--block"><span className="fld__l">Last name</span><input name="last_name" defaultValue={user.lastName} /></label>
          <label className="fld fld--block"><span className="fld__l">Phone</span><input type="tel" name="phone_number" defaultValue={user.phone} /></label>
          <label className="fld fld--block"><span className="fld__l">Date of birth</span><input type="date" name="date_of_birth" max={today()} defaultValue={user.birthday} /></label>
          <button className="btn btn--primary">Save profile</button>
          <p role="status">{saved}</p>
        </form>

        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const form = e.currentTarget;
            const f = new FormData(form);
            try {
              await changePassword(String(f.get("old")), String(f.get("new")), String(f.get("confirm")));
              resetCsrf();
              form.reset();
              setPass("Password changed.");
            } catch (err) {
              setPass(why(err));
            }
          }}
        >
          <h2 className="h3">Change password</h2>
          <label className="fld fld--block"><span className="fld__l">Current password</span><input type="password" name="old" required autoComplete="current-password" /></label>
          <label className="fld fld--block"><span className="fld__l">New password</span><input type="password" name="new" required autoComplete="new-password" /></label>
          <label className="fld fld--block"><span className="fld__l">Repeat new password</span><input type="password" name="confirm" required autoComplete="new-password" /></label>
          <button className="btn btn--secondary">Change password</button>
          <p role="status">{pass}</p>
        </form>
      </div>
    </div>
  );
}
