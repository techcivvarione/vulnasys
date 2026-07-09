import api from "./client";

// GET all users (admin only)
export const getUsers = () => {
  return api.get("/auth/admin/users");
};

// CREATE user
export const createUser = (data) => {
  return api.post("/auth/admin/create-user", data);
};

// UPDATE role
export const updateUserRole = (userId, role) => {
  return api.patch(`/auth/admin/users/${userId}/role`, { role });
};
